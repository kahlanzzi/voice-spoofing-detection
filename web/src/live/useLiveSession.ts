import { useCallback, useEffect, useRef, useState } from 'react'
import { apiFetch } from '../api/client'
import { ApiError, isHttpError } from '../api/errors'
import type { AnalysisWindow } from '../api/types'
import pcmWorkletUrl from './pcm-capture-worklet.js?url&no-inline'
import { floatToPcm16le, packetFrameCount } from './pcm'
import { liveErrorText, parseLiveMessage, type LiveReady, type LiveServerMessage, type RunningResult } from './protocol'

export type LivePhase = 'idle' | 'requesting' | 'connecting' | 'listening' | 'stopping' | 'complete' | 'error'

export interface LiveSessionView {
  phase: LivePhase
  message: string
  ready: LiveReady | null
  windows: AnalysisWindow[]
  runningResult: RunningResult | null
  trend: number | null
}

const INITIAL: LiveSessionView = { phase: 'idle', message: '', ready: null, windows: [], runningResult: null, trend: null }

interface Resources {
  stream: MediaStream | null
  context: AudioContext | null
  source: MediaStreamAudioSourceNode | null
  capture: AudioWorkletNode | null
  silentSink: GainNode | null
  socket: WebSocket | null
  ready: LiveReady | null
  stopRequested: boolean
  flushRequested: boolean
  finalReceived: boolean
  disposed: boolean
  nextWindowIndex: number
  pendingTrendIndex: number | null
  windows: AnalysisWindow[]
  runningResult: RunningResult | null
  disconnectNote: string | null
}

function newResources(): Resources {
  return { stream: null, context: null, source: null, capture: null, silentSink: null, socket: null, ready: null, stopRequested: false, flushRequested: false, finalReceived: false, disposed: false, nextWindowIndex: 0, pendingTrendIndex: null, windows: [], runningResult: null, disconnectNote: null }
}

function stopInput(resources: Resources): void {
  if (resources.source !== null) {
    resources.source.disconnect()
    resources.source = null
  }
  resources.stream?.getTracks().forEach((track) => {
    track.onended = null
    track.stop()
  })
  resources.stream = null
}

function releaseCapture(resources: Resources): void {
  stopInput(resources)
  if (resources.capture !== null) {
    resources.capture.port.onmessage = null
    resources.capture.disconnect()
    resources.capture = null
  }
  if (resources.silentSink !== null) {
    resources.silentSink.disconnect()
    resources.silentSink = null
  }
  if (resources.context !== null) {
    void resources.context.close().catch(() => undefined)
    resources.context = null
  }
}

function dispose(resources: Resources, closeSocket = true): void {
  if (resources.disposed) return
  resources.disposed = true
  releaseCapture(resources)
  const socket = resources.socket
  if (closeSocket && socket !== null && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
    try {
      if (socket.readyState === WebSocket.OPEN) socket.close(1000, 'Live check finished')
      else socket.close()
    } catch {
      // The socket may already be closing; local audio resources are still released.
    }
  }
}

function browserAudioError(error: unknown): string {
  if (error instanceof DOMException) {
    if (error.name === 'NotAllowedError' || error.name === 'SecurityError') return 'Microphone access was denied. Allow microphone access and try again.'
    if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') return 'No microphone is available on this device.'
    if (error.name === 'NotReadableError' || error.name === 'TrackStartError') return 'The microphone could not start. Check that another app is not using it.'
  }
  return 'This browser could not start microphone capture. Check microphone permissions and try again.'
}

function connectionCloseText(code: number): string {
  if (code === 4401) return liveErrorText('session_expired')
  if (code === 4400) return 'The live service rejected the audio format or session request. No result is available.'
  if (code === 4408) return 'The live check timed out or reached its maximum session duration. No final result is available.'
  if (code === 1009) return liveErrorText('message_too_large')
  if (code === 1013) return 'The live service is busy or unavailable. No final result is available.'
  return 'The live connection was interrupted. No final result is available.'
}

function localApiError(error: unknown): string {
  if (isHttpError(error)) {
    if (error.code === 'session_expired') return 'Your sign-in expired. Sign in again before starting a live check.'
    return 'Could not confirm your sign-in with the live service. Try again shortly.'
  }
  if (error instanceof ApiError && error.kind === 'network') return 'Could not reach the sign-in service. Check your connection and try again.'
  return 'The live check could not start. Try again shortly.'
}

function sameRunningResult(left: RunningResult | null, right: RunningResult | null): boolean {
  if (left === null || right === null) return left === right
  return left.spoof_probability === right.spoof_probability && left.prediction === right.prediction &&
    left.confidence === right.confidence && left.risk_level === right.risk_level
}

function isCurrent(ref: { current: Resources | null }, resources: Resources): boolean {
  return ref.current === resources && !resources.disposed
}

export function useLiveSession() {
  const [view, setView] = useState<LiveSessionView>(INITIAL)
  const resourcesRef = useRef<Resources | null>(null)

  const stop = useCallback(() => {
    const resources = resourcesRef.current
    if (resources === null || resources.disposed || resources.stopRequested) return
    resources.stopRequested = true
    if (resources.socket?.readyState === WebSocket.OPEN && resources.ready !== null) {
      setView((current) => ({ ...current, phase: 'stopping', message: resources.disconnectNote ?? 'Stopping microphone and waiting for the final server result.' }))
      stopInput(resources)
      if (resources.capture !== null) {
        resources.flushRequested = true
        try {
          resources.capture.port.postMessage({ type: 'flush' })
          return
        } catch {
          resourcesRef.current = null
          dispose(resources)
          setView((current) => ({ ...current, phase: 'error', message: 'The final microphone audio could not be sent. No final result is available.' }))
          return
        }
      }
      releaseCapture(resources)
      try {
        resources.socket.send(JSON.stringify({ type: 'stop' }))
      } catch {
        resourcesRef.current = null
        dispose(resources)
        setView((current) => ({ ...current, phase: 'error', message: 'The live connection closed before Stop could be sent. No final result is available.' }))
      }
    } else {
      dispose(resources)
      resourcesRef.current = null
      setView((current) => ({ ...current, phase: 'error', message: 'The connection ended before the live check could stop cleanly. No result is available.' }))
    }
  }, [])

  const reset = useCallback(() => {
    if (resourcesRef.current !== null) return
    setView(INITIAL)
  }, [])

  const start = useCallback(async () => {
    const old = resourcesRef.current
    if (old !== null) dispose(old)
    const resources = newResources()
    resourcesRef.current = resources
    setView({ ...INITIAL, phase: 'requesting', message: 'Checking your sign-in…' })

    try {
      // A failed WebSocket handshake has no browser-readable HTTP status; confirm the cookie/session first (§4.9).
      await apiFetch<unknown>('/api/session')
    } catch (error) {
      if (!isCurrent(resourcesRef, resources)) return
      resourcesRef.current = null
      dispose(resources)
      setView({ ...INITIAL, phase: 'error', message: localApiError(error) })
      return
    }

    if (!isCurrent(resourcesRef, resources)) return
    setView((current) => ({ ...current, message: 'Requesting microphone access…' }))

    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof window.AudioContext !== 'function' || typeof window.AudioWorkletNode !== 'function') {
        throw new Error('unsupported_browser')
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false })
      if (!isCurrent(resourcesRef, resources)) {
        stream.getTracks().forEach((track) => track.stop())
        return
      }
      resources.stream = stream
      resources.context = new window.AudioContext()
      await resources.context.audioWorklet.addModule(pcmWorkletUrl)
      if (!isCurrent(resourcesRef, resources)) {
        dispose(resources)
        return
      }

      const address = new URL('/api/live', window.location.href)
      address.protocol = address.protocol === 'https:' ? 'wss:' : 'ws:'
      const socket = new WebSocket(address)
      resources.socket = socket
      socket.binaryType = 'arraybuffer'
      socket.onopen = () => {
        if (!isCurrent(resourcesRef, resources)) return
        setView((current) => ({ ...current, phase: 'connecting', message: 'Connecting securely to the live analysis service…' }))
        try {
          socket.send(JSON.stringify({ type: 'start', sample_rate: resources.context!.sampleRate, format: 'pcm_s16le' }))
        } catch {
          resourcesRef.current = null
          dispose(resources)
          setView((current) => ({ ...current, phase: 'error', message: 'The live service did not accept the start request. No result is available.' }))
        }
      }
      socket.onerror = () => {
        if (!isCurrent(resourcesRef, resources) || resources.finalReceived) return
        resourcesRef.current = null
        dispose(resources)
        setView((current) => ({ ...current, phase: 'error', message: 'The live service could not be reached. No result is available.' }))
      }
      socket.onclose = (event) => {
        if (!isCurrent(resourcesRef, resources) || resources.finalReceived) return
        resourcesRef.current = null
        dispose(resources)
        setView((current) => ({ ...current, phase: 'error', message: connectionCloseText(event.code) }))
      }
      socket.onmessage = async (event) => {
        if (!isCurrent(resourcesRef, resources)) return
        if (typeof event.data !== 'string') {
          resourcesRef.current = null
          dispose(resources)
          setView((current) => ({ ...current, phase: 'error', message: 'The live service sent an invalid message. No result is available.' }))
          return
        }
        let message: LiveServerMessage
        try {
          message = parseLiveMessage(event.data)
        } catch (error) {
          resourcesRef.current = null
          dispose(resources)
          setView((current) => ({ ...current, phase: 'error', message: error instanceof Error ? error.message : 'The live service sent an invalid message.' }))
          return
        }

        if (message.type === 'error') {
          resourcesRef.current = null
          dispose(resources, false)
          setView((current) => ({ ...current, phase: 'error', message: liveErrorText(message.error.code) }))
          return
        }
        if (message.type === 'ready') {
          if (resources.ready !== null || message.is_mock) {
            resourcesRef.current = null
            dispose(resources)
            setView((current) => ({ ...current, phase: 'error', message: 'The service did not confirm a real live analyzer. No result is available.' }))
            return
          }
          resources.ready = message
          setView((current) => ({ ...current, ready: message }))
          try {
            const context = resources.context!
            const stream = resources.stream!
            const packetFrames = packetFrameCount(context.sampleRate, message.max_message_bytes)
            const capture = new AudioWorkletNode(context, 'pcm-capture', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], channelCountMode: 'max', processorOptions: { packetFrames } })
            capture.port.onmessage = (packet: MessageEvent<{ type?: string; samples?: ArrayBuffer }>) => {
              if (!isCurrent(resourcesRef, resources) || socket.readyState !== WebSocket.OPEN) return
              if (packet.data.type === 'flushed') {
                if (!resources.stopRequested || !resources.flushRequested) return
                resources.flushRequested = false
                releaseCapture(resources)
                try {
                  socket.send(JSON.stringify({ type: 'stop' }))
                } catch {
                  resourcesRef.current = null
                  dispose(resources)
                  setView((current) => ({ ...current, phase: 'error', message: 'The live connection closed before Stop could be sent. No final result is available.' }))
                }
                return
              }
              if (resources.stopRequested && !resources.flushRequested) return
              if (packet.data.type !== 'pcm' || !(packet.data.samples instanceof ArrayBuffer)) return
              const bytes = floatToPcm16le(new Float32Array(packet.data.samples))
              if (bytes.byteLength > message.max_message_bytes || socket.bufferedAmount > message.max_message_bytes * 4) {
                resourcesRef.current = null
                dispose(resources)
                setView((current) => ({ ...current, phase: 'error', message: 'The live connection could not keep up with microphone audio. No final result is available.' }))
                return
              }
              socket.send(bytes)
            }
            resources.source = context.createMediaStreamSource(stream)
            resources.capture = capture
            resources.silentSink = context.createGain()
            resources.silentSink.gain.value = 0
            resources.source.connect(capture)
            capture.connect(resources.silentSink)
            resources.silentSink.connect(context.destination)
            await context.resume()
            if (!isCurrent(resourcesRef, resources)) return
            for (const track of stream.getAudioTracks()) {
              track.onended = () => {
                if (!isCurrent(resourcesRef, resources) || resources.stopRequested) return
                resources.disconnectNote = 'The microphone disconnected. Finalizing completed windows.'
                stop()
              }
            }
            setView((current) => ({ ...current, phase: 'listening', message: 'Microphone is active. Audio is analyzed in memory by the server.' }))
          } catch {
            resourcesRef.current = null
            dispose(resources)
            setView((current) => ({ ...current, phase: 'error', message: 'Microphone capture could not be initialized. No result is available.' }))
          }
          return
        }

        if (resources.ready === null) {
          resourcesRef.current = null
          dispose(resources)
          setView((current) => ({ ...current, phase: 'error', message: 'The live service sent data before confirming its session. No result is available.' }))
          return
        }
        if (message.type === 'window_update') {
          const expectedStart = resources.nextWindowIndex * resources.ready.window_s
          const expectedEnd = (resources.nextWindowIndex + 1) * resources.ready.window_s
          const nextWindows = [...resources.windows, message.window]
          const kept = nextWindows.filter((window) => window.p !== null).length
          const enoughSpeech = kept >= resources.ready.warmup_kept_windows
          if (resources.pendingTrendIndex !== null || message.window.index !== resources.nextWindowIndex ||
            message.window.start_s !== expectedStart || message.window.end_s !== expectedEnd ||
            (message.running_result === null) !== !enoughSpeech) {
            resourcesRef.current = null
            dispose(resources)
            setView((current) => ({ ...current, phase: 'error', message: 'The live service returned windows out of order. No result is available.' }))
            return
          }
          resources.runningResult = message.running_result
          resources.pendingTrendIndex = message.window.index
          resources.nextWindowIndex += 1
          resources.windows.push(message.window)
          setView((current) => ({ ...current, windows: [...current.windows, message.window], runningResult: message.running_result }))
          return
        }
        if (message.type === 'trend') {
          const kept = resources.windows.filter((window) => window.p !== null).length
          if (resources.pendingTrendIndex !== message.window_index || (message.last5_mean_p === null) !== (kept < 5)) {
            resourcesRef.current = null
            dispose(resources)
            setView((current) => ({ ...current, phase: 'error', message: 'The live service returned an out-of-order trend. No result is available.' }))
            return
          }
          resources.pendingTrendIndex = null
          setView((current) => ({ ...current, trend: message.last5_mean_p }))
          return
        }
        if (message.type === 'final') {
          const kept = resources.windows.filter((window) => window.p !== null).length
          const enoughSpeech = kept >= resources.ready.warmup_kept_windows
          if (resources.pendingTrendIndex !== null || message.session_id !== resources.ready.session_id || message.windows_total !== resources.windows.length || message.windows_kept !== kept ||
            (message.running_result === null) !== !enoughSpeech || !sameRunningResult(message.running_result, resources.runningResult)) {
            resourcesRef.current = null
            dispose(resources)
            setView((current) => ({ ...current, phase: 'error', message: 'The live service final result did not match the received windows. No result is available.' }))
            return
          }
          resources.finalReceived = true
          resourcesRef.current = null
          dispose(resources, false)
          setView((current) => ({ ...current, phase: 'complete', runningResult: message.running_result, message: resources.disconnectNote ?? (message.running_result === null ? 'More speech was needed. No verdict is available.' : 'Live check complete. The final result came from the server.') }))
        }
      }
    } catch (error) {
      if (!isCurrent(resourcesRef, resources)) return
      resourcesRef.current = null
      dispose(resources)
      const text = error instanceof Error && error.message === 'unsupported_browser'
        ? 'Live microphone capture requires a browser with microphone access and AudioWorklet support.'
        : error instanceof DOMException ? browserAudioError(error) : 'Microphone capture could not start. Check permissions and try again.'
      setView((current) => ({ ...current, phase: 'error', message: text }))
    }
  }, [stop])

  useEffect(() => () => {
    const resources = resourcesRef.current
    resourcesRef.current = null
    if (resources !== null) dispose(resources)
  }, [])

  return { view, start, stop, reset }
}
