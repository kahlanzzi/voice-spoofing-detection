import type { AnalysisWindow, PolicyProvenance, RiskLevel, Verdict } from '../api/types'

export interface LiveReady {
  type: 'ready'
  session_id: string
  window_s: number
  warmup_kept_windows: number
  max_message_bytes: number
  idle_timeout_s: number
  max_session_s: number
  is_mock: false
}

export interface RunningResult {
  spoof_probability: number
  prediction: Verdict
  confidence: number
  risk_level: RiskLevel
}

export interface LiveWindowUpdate {
  type: 'window_update'
  model_version: string
  profile_version: string
  policy_version: string
  bundle_manifest_sha256: string
  threshold: number
  uncertain_band: [number, number]
  policy_provenance: PolicyProvenance
  window: AnalysisWindow
  running_result: RunningResult | null
}

export interface LiveTrend {
  type: 'trend'
  window_index: number
  last5_mean_p: number | null
}

export interface LiveFinal {
  type: 'final'
  session_id: string
  windows_total: number
  windows_kept: number
  running_result: RunningResult | null
}

export interface LiveError {
  type: 'error'
  error: { code: string; message: string; request_id: null }
  session_id: string | null
  retry_after_s?: number
}

export type LiveServerMessage = LiveReady | LiveWindowUpdate | LiveTrend | LiveFinal | LiveError

const VERDICTS = new Set<Verdict>(['synthetic', 'uncertain', 'authentic'])
const RISKS = new Set<RiskLevel>(['LOW', 'MEDIUM', 'HIGH'])
const LIVE_ID = /^live_[0-9a-f]{32}$/
const SHA256 = /^[0-9a-f]{64}$/

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function finite(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

function positiveInteger(value: unknown): value is number {
  return Number.isSafeInteger(value) && Number(value) > 0
}

function nonNegativeInteger(value: unknown): value is number {
  return Number.isSafeInteger(value) && Number(value) >= 0
}

function runningResult(value: unknown): value is RunningResult {
  return record(value) && finite(value.spoof_probability) && value.spoof_probability >= 0 && value.spoof_probability <= 1 &&
    VERDICTS.has(value.prediction as Verdict) && finite(value.confidence) && value.confidence >= 0 && value.confidence <= 1 &&
    RISKS.has(value.risk_level as RiskLevel)
}

function windowValue(value: unknown): value is AnalysisWindow {
  return record(value) && Number.isSafeInteger(value.index) && Number(value.index) >= 0 &&
    finite(value.start_s) && finite(value.end_s) && value.start_s >= 0 && value.end_s > value.start_s &&
    (value.p === null || (finite(value.p) && value.p >= 0 && value.p <= 1)) &&
    (VERDICTS.has(value.label as Verdict) || value.label === 'no_speech') &&
    ((value.label === 'no_speech') === (value.p === null))
}

function policyProvenance(value: unknown): value is PolicyProvenance {
  return record(value) && finite(value.threshold) && value.threshold >= 0 && value.threshold <= 1 &&
    finite(value.half_width) && value.half_width >= 0 && value.half_width <= 1 &&
    finite(value.target_deferral) && value.target_deferral >= 0 && value.target_deferral <= 1 &&
    finite(value.deferral_on_fit) && value.deferral_on_fit >= 0 && value.deferral_on_fit <= 1 &&
    nonNegativeInteger(value.n_spoof_fit) && nonNegativeInteger(value.n_bonafide_fit) &&
    typeof value.model_version === 'string' && typeof value.bundle_manifest_sha256 === 'string' && SHA256.test(value.bundle_manifest_sha256)
}

export function parseLiveMessage(text: string): LiveServerMessage {
  let value: unknown
  try {
    value = JSON.parse(text)
  } catch {
    throw new Error('The live service sent an unreadable message.')
  }
  if (!record(value) || typeof value.type !== 'string') throw new Error('The live service sent an invalid message.')

  switch (value.type) {
    case 'ready':
      if (typeof value.session_id !== 'string' || !LIVE_ID.test(value.session_id) ||
        !positiveInteger(value.window_s) || !positiveInteger(value.warmup_kept_windows) ||
        !positiveInteger(value.max_message_bytes) || value.max_message_bytes < 2 || value.max_message_bytes % 2 !== 0 ||
        !positiveInteger(value.idle_timeout_s) || !positiveInteger(value.max_session_s) || value.is_mock !== false) {
        throw new Error('The live service returned invalid session limits or a non-production analyzer.')
      }
      return value as unknown as LiveReady
    case 'window_update': {
      const band = value.uncertain_band
      if (typeof value.model_version !== 'string' || typeof value.profile_version !== 'string' || typeof value.policy_version !== 'string' ||
        typeof value.bundle_manifest_sha256 !== 'string' || !SHA256.test(value.bundle_manifest_sha256) ||
        !finite(value.threshold) || !Array.isArray(band) || band.length !== 2 || !finite(band[0]) || !finite(band[1]) ||
        band[0] < 0 || band[1] > 1 || band[0] > value.threshold || value.threshold > band[1] ||
        !policyProvenance(value.policy_provenance) || value.policy_provenance.model_version !== value.model_version ||
        value.policy_provenance.bundle_manifest_sha256 !== value.bundle_manifest_sha256 || !windowValue(value.window) ||
        !(value.running_result === null || runningResult(value.running_result))) {
        throw new Error('The live service returned an invalid audio-window result.')
      }
      return value as unknown as LiveWindowUpdate
    }
    case 'trend':
      if (!Number.isSafeInteger(value.window_index) || Number(value.window_index) < 0 ||
        !(value.last5_mean_p === null || (finite(value.last5_mean_p) && value.last5_mean_p >= 0 && value.last5_mean_p <= 1))) {
        throw new Error('The live service returned an invalid trend update.')
      }
      return value as unknown as LiveTrend
    case 'final':
      if (typeof value.session_id !== 'string' || !LIVE_ID.test(value.session_id) ||
        !nonNegativeInteger(value.windows_total) || !nonNegativeInteger(value.windows_kept) || value.windows_kept > value.windows_total ||
        !(value.running_result === null || runningResult(value.running_result))) {
        throw new Error('The live service returned an invalid final result.')
      }
      return value as unknown as LiveFinal
    case 'error':
      if (!record(value.error) || typeof value.error.code !== 'string' || typeof value.error.message !== 'string' ||
        value.error.request_id !== null || !(value.session_id === null || (typeof value.session_id === 'string' && LIVE_ID.test(value.session_id))) ||
        (value.error.code === 'analysis_unavailable' ? !positiveInteger(value.retry_after_s) : value.retry_after_s !== undefined)) {
        throw new Error('The live service returned an invalid error.')
      }
      return value as unknown as LiveError
    default:
      throw new Error('The live service sent an unsupported message.')
  }
}

export function liveErrorText(code: string): string {
  switch (code) {
    case 'analysis_unavailable': return 'Live analysis is unavailable or busy. Please try again later.'
    case 'live_overloaded': return 'The analysis service is busy. Stop this check and try again later.'
    case 'analysis_timeout': return 'A live audio window took too long. Stop and try again later.'
    case 'session_expired': return 'Your sign-in expired. Sign in again before starting a live check.'
    case 'unsupported_audio': return 'This microphone sample rate is not supported by the live service.'
    case 'message_too_large': return 'The microphone audio packet exceeded the live service limit.'
    case 'live_idle_timeout': return 'The live check ended after the audio stream timed out.'
    case 'live_too_long': return 'The live check reached its time limit.'
    case 'invalid_request': return 'The live service rejected the audio session. Start a new check to try again.'
    default: return 'The live check ended because of a service error. No result is available.'
  }
}
