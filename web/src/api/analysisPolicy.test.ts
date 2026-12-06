import { describe, expect, it } from 'vitest'
import { parseAnalysis } from '../upload/analysis'
import { parsePolicy } from './analysisPolicy'

const base = { prediction: 'uncertain', confidence: 0.99, risk_level: 'MEDIUM', request_id: `req_${'a'.repeat(32)}`,
  model_version: 'model-v2', profile_version: 'profile-v1', policy_version: 'risk-v2', notice: 'Decision support only.' }
const half = 0.15
const real = { ...base, spoof_probability: 0.61, threshold: 0.6, uncertain_band: [0.6 - half, 0.6 + half],
  policy_provenance: { threshold: 0.6, half_width: half, target_deferral: 0.1, deferral_on_fit: 0.09,
    n_spoof_fit: 669, n_bonafide_fit: 660, model_version: 'model-v2', bundle_manifest_sha256: 'a'.repeat(64) },
  windows: [{ index: 0, start_s: 0, end_s: 2, p: null, label: 'no_speech' },
    { index: 1, start_s: 2, end_s: 4, p: 0.61, label: 'uncertain' }] }

describe('D63 response parsing', () => {
  it('preserves unrounded probabilities, provenance and server labels', () => {
    expect(parseAnalysis(real)).toEqual(real)
  })
  it('accepts summary scalars without creating windows', () => {
    const { windows: omitted, ...summary } = real
    expect(omitted).toHaveLength(2)
    expect(parseAnalysis(summary)).toEqual(summary)
  })
  it('keeps eight-field legacy responses and explicit null mock values unavailable', () => {
    expect(parsePolicy(base)).toBeUndefined()
    expect(parseAnalysis(base)).toEqual(base)
    const mock = { ...base, spoof_probability: null, threshold: null, uncertain_band: null, policy_provenance: null, windows: null }
    expect(parseAnalysis(mock)).toEqual(mock)
  })
  it.each([
    { spoof_probability: NaN }, { spoof_probability: Infinity }, { spoof_probability: 1.1 },
    { threshold: null }, { uncertain_band: [0.9, 0.2] }, { policy_provenance: null },
    { policy_provenance: { ...real.policy_provenance, model_version: 'different' } },
    { policy_provenance: { ...real.policy_provenance, n_spoof_fit: 0 } },
    { windows: [{ ...real.windows[0], p: 0.5 }] }, { windows: [{ ...real.windows[0], label: 'authentic' }] },
    { windows: [{ ...real.windows[0], index: 1 }] }, { windows: [{ ...real.windows[0], end_s: 1 }] },
  ])('rejects malformed policy/window data %j', (change) => {
    expect(parseAnalysis({ ...real, ...change })).toBeNull()
  })
  it('does not derive the verdict or risk from p', () => {
    expect(parseAnalysis({ ...real, prediction: 'authentic', risk_level: 'HIGH' })).toMatchObject({ prediction: 'authentic', risk_level: 'HIGH' })
  })
  it('rejects non-null calibrated evidence attached to a mock record', () => {
    expect(parseAnalysis({ ...real, model_version: 'mock', policy_provenance: { ...real.policy_provenance, model_version: 'mock' } })).toBeNull()
  })
})
