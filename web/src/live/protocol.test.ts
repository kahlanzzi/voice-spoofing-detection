import { describe, expect, it } from 'vitest'
import { liveErrorText, parseLiveMessage } from './protocol'

const ready = { type: 'ready', session_id: `live_${'a'.repeat(32)}`, window_s: 2, warmup_kept_windows: 3, max_message_bytes: 65536, idle_timeout_s: 30, max_session_s: 600, is_mock: false }
const result = { spoof_probability: 0.2, prediction: 'authentic', confidence: 0.8, risk_level: 'LOW' }
const update = { type: 'window_update', model_version: 'crnn-v2', profile_version: 'f3', policy_version: 'v2', bundle_manifest_sha256: 'a'.repeat(64), threshold: 0.6, uncertain_band: [0.5, 0.7], policy_provenance: { threshold: 0.6, half_width: 0.1, target_deferral: 0.1, deferral_on_fit: 0.1, n_spoof_fit: 12, n_bonafide_fit: 12, model_version: 'crnn-v2', bundle_manifest_sha256: 'a'.repeat(64) }, window: { index: 0, start_s: 0, end_s: 2, p: 0.2, label: 'authentic' }, running_result: null }

describe('parseLiveMessage', () => {
  it('accepts ready limits from the server and rejects mock', () => {
    expect(parseLiveMessage(JSON.stringify(ready))).toMatchObject({ type: 'ready', max_message_bytes: 65536 })
    expect(() => parseLiveMessage(JSON.stringify({ ...ready, is_mock: true }))).toThrow(/non-production analyzer/)
  })

  it('accepts the server window label and rejects an inconsistent no-speech value', () => {
    expect(parseLiveMessage(JSON.stringify(update))).toMatchObject({ type: 'window_update', window: { label: 'authentic' } })
    expect(() => parseLiveMessage(JSON.stringify({ ...update, window: { ...update.window, p: 0.2, label: 'no_speech' } }))).toThrow(/audio-window result/)
  })

  it('accepts trends, final results and errors without inventing probabilities', () => {
    const id = ready.session_id
    expect(parseLiveMessage(JSON.stringify({ type: 'trend', window_index: 2, last5_mean_p: null }))).toMatchObject({ type: 'trend', last5_mean_p: null })
    expect(parseLiveMessage(JSON.stringify({ type: 'final', session_id: id, windows_total: 1, windows_kept: 1, running_result: result }))).toMatchObject({ type: 'final', running_result: result })
    expect(parseLiveMessage(JSON.stringify({ type: 'error', error: { code: 'analysis_unavailable', message: 'busy', request_id: null }, session_id: null, retry_after_s: 30 }))).toMatchObject({ type: 'error', session_id: null })
  })

  it('rejects malformed and unknown server messages', () => {
    expect(() => parseLiveMessage('{')).toThrow(/unreadable/)
    expect(() => parseLiveMessage(JSON.stringify({ type: 'trend', window_index: 1, last5_mean_p: 2 }))).toThrow(/trend update/)
    expect(() => parseLiveMessage(JSON.stringify({ type: 'made_up' }))).toThrow(/unsupported/)
  })
})

it('maps service codes to safe, local wording', () => {
  expect(liveErrorText('analysis_unavailable')).toMatch(/unavailable or busy/)
  expect(liveErrorText('private_internal_detail')).toBe('The live check ended because of a service error. No result is available.')
})
