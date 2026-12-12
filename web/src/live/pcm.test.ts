import { describe, expect, it } from 'vitest'
import { floatToPcm16le, packetFrameCount } from './pcm'

describe('floatToPcm16le', () => {
  it('encodes mono float samples as signed little-endian PCM16 with clipping', () => {
    const bytes = new Uint8Array(floatToPcm16le(new Float32Array([-1, -0.5, 0, 0.5, 1, 2])))
    expect([...bytes]).toEqual([0, 128, 0, 192, 0, 0, 0, 64, 255, 127, 255, 127])
  })

  it('returns an empty packet for no captured samples', () => {
    expect(floatToPcm16le(new Float32Array()).byteLength).toBe(0)
  })
})

describe('packetFrameCount', () => {
  it('uses the negotiated size cap and the native rate', () => {
    expect(packetFrameCount(48000, 1200)).toBe(600)
    expect(packetFrameCount(8000, 65536)).toBe(800)
    expect(packetFrameCount(192000, 65536)).toBe(19200)
  })

  it('rejects invalid limits', () => {
    expect(() => packetFrameCount(0, 10)).toThrow(RangeError)
    expect(() => packetFrameCount(8000, 1)).toThrow(RangeError)
  })
})
