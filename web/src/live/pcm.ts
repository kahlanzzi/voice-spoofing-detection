// Convert captured mono float samples to the exact wire format in api_design §4.9.
export function floatToPcm16le(samples: Float32Array): ArrayBuffer {
  const output = new ArrayBuffer(samples.length * 2)
  const view = new DataView(output)
  for (let index = 0; index < samples.length; index += 1) {
    const sample = Math.max(-1, Math.min(1, samples[index] ?? 0))
    view.setInt16(index * 2, Math.round(sample < 0 ? sample * 32768 : sample * 32767), true)
  }
  return output
}

export function packetFrameCount(sampleRate: number, maxMessageBytes: number): number {
  if (!Number.isSafeInteger(sampleRate) || sampleRate <= 0 || !Number.isSafeInteger(maxMessageBytes) || maxMessageBytes < 2) {
    throw new RangeError('Live audio limits are invalid.')
  }
  // Aim for about 100 ms per message, while respecting the cap supplied by `ready`.
  return Math.max(1, Math.min(Math.floor(sampleRate / 10), Math.floor(maxMessageBytes / 2)))
}
