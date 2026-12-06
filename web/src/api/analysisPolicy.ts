import type { AnalysisDetail, AnalysisSummary, AnalysisWindow, PolicyProvenance } from './types'

const FIELDS = ['spoof_probability', 'threshold', 'uncertain_band', 'policy_provenance'] as const
type PolicyFields = Pick<AnalysisSummary, (typeof FIELDS)[number]>
type ParsedPolicy = PolicyFields & Partial<Pick<AnalysisDetail, 'windows'>>
const object = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
const probability = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 1
const positiveInteger = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v > 0

function provenance(v: unknown): v is PolicyProvenance {
  return object(v) && probability(v.threshold) && probability(v.half_width)
    && probability(v.target_deferral) && probability(v.deferral_on_fit)
    && positiveInteger(v.n_spoof_fit) && positiveInteger(v.n_bonafide_fit)
    && typeof v.model_version === 'string' && v.model_version !== ''
    && typeof v.bundle_manifest_sha256 === 'string' && /^[a-f0-9]{64}$/.test(v.bundle_manifest_sha256)
}

function windows(v: unknown): v is AnalysisWindow[] {
  return Array.isArray(v) && v.length > 0 && v.length <= 30 && v.every((w: unknown, index) =>
    object(w) && w.index === index && w.start_s === index * 2 && w.end_s === (index + 1) * 2
    && (w.label === 'no_speech' ? w.p === null
      : ['authentic', 'uncertain', 'synthetic'].includes(String(w.label)) && probability(w.p)))
}

// undefined: legacy eight-field response. null: malformed D63 data; fail the whole response.
// Validate the contract without recomputing server labels or the decision from p.
export function parsePolicy(value: unknown): ParsedPolicy | null | undefined {
  if (!object(value)) return null
  if (!FIELDS.some((field) => field in value) && !('windows' in value)) return undefined
  const allNull = FIELDS.every((field) => value[field] === null)
  if (value.model_version === 'mock' && !allNull) return null
  const band = value.uncertain_band
  if (!allNull && !(probability(value.spoof_probability) && probability(value.threshold)
    && Array.isArray(band) && band.length === 2 && probability(band[0]) && probability(band[1])
    && band[0] <= value.threshold && value.threshold <= band[1]
    && provenance(value.policy_provenance)
    && value.policy_provenance.model_version === value.model_version
    && value.policy_provenance.threshold === value.threshold
    && band[0] === value.threshold - value.policy_provenance.half_width
    && band[1] === value.threshold + value.policy_provenance.half_width)) return null
  if ('windows' in value && (allNull ? value.windows !== null : !windows(value.windows))) return null
  const result = Object.fromEntries(FIELDS.map((field) => [field, value[field]])) as PolicyFields
  return 'windows' in value ? { ...result, windows: value.windows as AnalysisWindow[] | null } : result
}
