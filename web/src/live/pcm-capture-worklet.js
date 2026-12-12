/* global AudioWorkletProcessor, registerProcessor */
class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super()
    const packetFrames = options.processorOptions?.packetFrames
    if (!Number.isSafeInteger(packetFrames) || packetFrames < 1) throw new Error('Invalid PCM packet size')
    this.packetFrames = packetFrames
    this.samples = new Float32Array(packetFrames)
    this.offset = 0
    this.port.onmessage = (event) => {
      if (event.data?.type !== 'flush') return
      if (this.offset > 0) {
        const tail = this.samples.slice(0, this.offset)
        this.port.postMessage({ type: 'pcm', samples: tail.buffer }, [tail.buffer])
        this.offset = 0
      }
      this.port.postMessage({ type: 'flushed' })
    }
  }

  process(inputs, outputs) {
    for (const output of outputs) for (const channel of output) channel.fill(0)
    const channels = inputs[0]
    if (!channels || channels.length === 0) return true
    const frames = channels[0]?.length ?? 0
    for (let frame = 0; frame < frames; frame += 1) {
      let mono = 0
      for (let channel = 0; channel < channels.length; channel += 1) mono += channels[channel]?.[frame] ?? 0
      this.samples[this.offset++] = mono / channels.length
      if (this.offset === this.packetFrames) {
        const packet = this.samples
        this.port.postMessage({ type: 'pcm', samples: packet.buffer }, [packet.buffer])
        this.samples = new Float32Array(this.packetFrames)
        this.offset = 0
      }
    }
    return true
  }
}

registerProcessor('pcm-capture', PcmCaptureProcessor)
