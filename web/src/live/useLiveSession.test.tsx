import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useLiveSession } from './useLiveSession'

const liveId = `live_${'b'.repeat(32)}`
const sockets = vi.hoisted(() => ({ current: null as FakeSocket | null }))
const captures = vi.hoisted(() => ({ current: null as FakeCapture | null }))
const server = vi.hoisted(() => ({ unavailable: false }))

class FakeSocket {
  static OPEN = 1
  static CONNECTING = 0
  readyState = 0
  bufferedAmount = 0
  binaryType = 'blob'
  onopen: (() => void) | null = null
  onerror: (() => void) | null = null
  onclose: ((event: { code: number }) => void) | null = null
  onmessage: ((event: { data: unknown }) => void) | null = null
  readonly sent: Array<string | ArrayBuffer> = []
  constructor(readonly address: URL) {
    sockets.current = this
    queueMicrotask(() => { this.readyState = FakeSocket.OPEN; this.onopen?.() })
  }
  send(data: string | ArrayBuffer): void {
    this.sent.push(data)
    if (typeof data === 'string' && JSON.parse(data).type === 'start') {
      queueMicrotask(() => {
        if (server.unavailable) {
          this.message({ type: 'error', error: { code: 'analysis_unavailable', message: 'internal path /private/worker', request_id: null }, session_id: null, retry_after_s: 30 })
          this.close(1013)
        } else {
          this.message({ type: 'ready', session_id: liveId, window_s: 2, warmup_kept_windows: 3, max_message_bytes: 2048, idle_timeout_s: 30, max_session_s: 600, is_mock: false })
        }
      })
    }
  }
  close(code = 1000): void {
    this.readyState = 3
    this.onclose?.({ code })
  }
  message(body: unknown): void { this.onmessage?.({ data: JSON.stringify(body) }) }
}

class FakeCapture {
  port: {
    onmessage: ((event: MessageEvent<{ type: string; samples?: ArrayBuffer }>) => void) | null
    postMessage: (message: { type: string }) => void
  } = {
    onmessage: null,
    postMessage: (message) => {
      if (message.type !== 'flush') return
      const tail = new Float32Array([0.25]).buffer
      captures.current?.port.onmessage?.({ data: { type: 'pcm', samples: tail } } as MessageEvent<{ type: string; samples?: ArrayBuffer }>)
      captures.current?.port.onmessage?.({ data: { type: 'flushed' } } as MessageEvent<{ type: string; samples?: ArrayBuffer }>)
    },
  }
  connect = vi.fn()
  disconnect = vi.fn()
  constructor() { captures.current = this }
}

class FakeAudioContext {
  sampleRate = 48000
  destination = {}
  audioWorklet = { addModule: vi.fn(async (): Promise<void> => undefined) }
  close = vi.fn(async () => undefined)
  resume = vi.fn(async () => undefined)
  createMediaStreamSource = vi.fn(() => ({ connect: vi.fn(), disconnect: vi.fn() }))
  createGain = vi.fn(() => ({ gain: { value: 1 }, connect: vi.fn(), disconnect: vi.fn() }))
}

function Harness() {
  const { view, start, stop } = useLiveSession()
  return <><p>{view.phase}</p><p>{view.message}</p><p>{view.ready ? 'Limits: ' + view.ready.window_s + '/' + view.ready.warmup_kept_windows : 'No limits'}</p><button onClick={() => void start()}>Start</button><button onClick={stop}>Stop</button></>
}

beforeEach(() => {
  sockets.current = null
  captures.current = null
  server.unavailable = false
  const track = { onended: null as (() => void) | null, stop: vi.fn() }
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: vi.fn(async () => ({ getTracks: () => [track], getAudioTracks: () => [track] })) } })
  vi.stubGlobal('AudioContext', FakeAudioContext)
  vi.stubGlobal('AudioWorkletNode', FakeCapture)
  vi.stubGlobal('WebSocket', FakeSocket)
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ username: 'analyst01', signed_in_at: '2026-12-12T10:00:00Z', expires_at: '2026-12-12T11:00:00Z' }), { status: 200, headers: { 'Content-Type': 'application/json' } })))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks() })

describe('useLiveSession', () => {
  it('checks the session, starts native-rate PCM capture, sends Stop, and shows only the final server message', async () => {
    render(<Harness />)
    await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
    await waitFor(() => expect(screen.getByText('listening')).toBeTruthy())

    expect(fetch).toHaveBeenCalledWith('/api/session', expect.objectContaining({ method: 'GET', credentials: 'same-origin' }))
    expect(sockets.current?.address.pathname).toBe('/api/live')
    expect(sockets.current?.address.protocol).toBe('ws:')
    expect(sockets.current?.sent[0]).toBe(JSON.stringify({ type: 'start', sample_rate: 48000, format: 'pcm_s16le' }))
    expect(captures.current).not.toBeNull()
    expect(screen.getByText('Limits: 2/3')).toBeTruthy()

    const samples = new Float32Array([-1, 0, 0.5])
    act(() => captures.current?.port.onmessage?.({ data: { type: 'pcm', samples: samples.buffer } } as MessageEvent<{ type: string; samples: ArrayBuffer }>))
    const packet = sockets.current?.sent.find((message) => message instanceof ArrayBuffer)
    expect(packet).toBeInstanceOf(ArrayBuffer)
    expect([...new Uint8Array(packet as ArrayBuffer)]).toEqual([0, 128, 0, 0, 0, 64])

    await act(async () => { screen.getByRole('button', { name: 'Stop' }).click() })
    expect(sockets.current?.sent.at(-1)).toBe(JSON.stringify({ type: 'stop' }))
    const flushedPacket = sockets.current?.sent.at(-2)
    expect(flushedPacket).toBeInstanceOf(ArrayBuffer)
    expect([...new Uint8Array(flushedPacket as ArrayBuffer)]).toEqual([0, 32])
    expect(screen.getByText('stopping')).toBeTruthy()

    await act(async () => sockets.current?.message({ type: 'final', session_id: liveId, windows_total: 0, windows_kept: 0, running_result: null }))
    expect(screen.getByText('complete')).toBeTruthy()
    expect(screen.getByText('More speech was needed. No verdict is available.')).toBeTruthy()
  })

  it('releases microphone permission granted after Stop without opening a socket', async () => {
    let grant!: (stream: MediaStream) => void
    const track = { stop: vi.fn() }
    vi.mocked(navigator.mediaDevices.getUserMedia).mockImplementation(() => new Promise((resolve) => { grant = resolve }))
    render(<Harness />)
    await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
    await waitFor(() => expect(navigator.mediaDevices.getUserMedia).toHaveBeenCalled())
    act(() => screen.getByRole('button', { name: 'Stop' }).click())
    await act(async () => grant({ getTracks: () => [track] } as unknown as MediaStream))
    expect(track.stop).toHaveBeenCalledOnce()
    expect(sockets.current).toBeNull()
  })
  it('shows a safe no-result state when the analyzer refuses a mock-backed live session', async () => {
    server.unavailable = true
    render(<Harness />)
    await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
    await waitFor(() => expect(screen.getByText('error')).toBeTruthy())
    expect(screen.getByText('Live analysis is unavailable or busy. Please try again later.')).toBeTruthy()
    expect(screen.queryByText(/internal path/)).toBeNull()
    expect(screen.queryByText(/spoof_probability/i)).toBeNull()
  })
})


it('reports denied microphone permission without opening a live socket', async () => {
  vi.mocked(navigator.mediaDevices.getUserMedia).mockRejectedValue(new DOMException('Denied', 'NotAllowedError'))
  render(<Harness />)
  await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
  await waitFor(() => expect(screen.getByText('error')).toBeTruthy())
  expect(screen.getByText('Microphone access was denied. Allow microphone access and try again.')).toBeTruthy()
  expect(sockets.current).toBeNull()
})

it('releases microphone and worklet after an abnormal socket close', async () => {
  const track = { onended: null, stop: vi.fn() }
  const closed = vi.fn(async () => undefined)
  vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [track], getAudioTracks: () => [track] } as unknown as MediaStream)
  vi.stubGlobal('AudioContext', class extends FakeAudioContext { close = closed })
  render(<Harness />)
  await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
  await waitFor(() => expect(screen.getByText('listening')).toBeTruthy())
  act(() => sockets.current?.close(1013))
  expect(screen.getByText('error')).toBeTruthy()
  expect(screen.getByText('The live service is busy or unavailable. No final result is available.')).toBeTruthy()
  expect(track.stop).toHaveBeenCalledOnce()
  expect(closed).toHaveBeenCalledOnce()
  expect(captures.current?.port.onmessage).toBeNull()
})

it('releases active capture and the socket on route unmount', async () => {
  const track = { onended: null, stop: vi.fn() }
  vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [track], getAudioTracks: () => [track] } as unknown as MediaStream)
  const { unmount } = render(<Harness />)
  await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
  await waitFor(() => expect(screen.getByText('listening')).toBeTruthy())
  const socket = sockets.current
  unmount()
  expect(track.stop).toHaveBeenCalledOnce()
  expect(socket?.readyState).toBe(3)
  expect(captures.current?.port.onmessage).toBeNull()
})

it('does not restart capture if the worklet loads after Stop', async () => {
  let finishModule!: () => void
  const track = { onended: null, stop: vi.fn() }
  const closed = vi.fn(async () => undefined)
  vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [track], getAudioTracks: () => [track] } as unknown as MediaStream)
  vi.stubGlobal('AudioContext', class extends FakeAudioContext {
    close = closed
    audioWorklet = { addModule: vi.fn(() => new Promise<void>((resolve) => { finishModule = resolve })) }
  })
  render(<Harness />)
  await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
  await waitFor(() => expect(finishModule).toBeTypeOf('function'))
  act(() => screen.getByRole('button', { name: 'Stop' }).click())
  await act(async () => finishModule())
  expect(track.stop).toHaveBeenCalledOnce()
  expect(closed).toHaveBeenCalledOnce()
  expect(sockets.current).toBeNull()
})

it('flushes and finalizes completed windows when the microphone device ends', async () => {
  const track = { onended: null as (() => void) | null, stop: vi.fn() }
  vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [track], getAudioTracks: () => [track] } as unknown as MediaStream)
  render(<Harness />)
  await act(async () => { screen.getByRole('button', { name: 'Start' }).click() })
  await waitFor(() => expect(screen.getByText('listening')).toBeTruthy())
  act(() => track.onended?.())
  expect(sockets.current?.sent.at(-1)).toBe(JSON.stringify({ type: 'stop' }))
  expect(track.stop).toHaveBeenCalledOnce()
  await act(async () => sockets.current?.message({ type: 'final', session_id: liveId, windows_total: 0, windows_kept: 0, running_result: null }))
  expect(screen.getByText('complete')).toBeTruthy()
  expect(screen.getByText('The microphone disconnected. Finalizing completed windows.')).toBeTruthy()
})
