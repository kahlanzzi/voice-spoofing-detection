// The figures behind S9 Overview (Stage 18 Phase 2, step 1): two GET /api/stats calls (docs/api_design.md §4.7),
// decided with Malak on 5 Dec.
//   A: no dates, so the API's default period: the last 7 days including today, counted in its own `time_zone`. The
//      browser never picks "today" (its clock and zone may differ from the server's; §4.7: today is the day of
//      generated_at).
//   B: the period of the same length just before A (period.ts previousPeriod), asked with explicit from and to. B is
//      sent only after A has answered, because its dates come from A.
// A failed → the whole answer is failed (statistics unavailable + Retry). B failed → `previous: null`, and the page
// says "Previous period not available"; the A figures are shown as usual.
//
// As in history/history.ts: the state lives in the page, not here (one reader, nothing kept after leaving); concurrent
// calls share one load, so StrictMode's second effect sends nothing; no timer and no polling. A 401 on either call is
// apiFetch's (it expires the session and the guard goes to S1), so the answer is null and nothing flashes. A load that
// started before the session ended is dropped too, and B is not sent if the session ended while A was in flight.
//
// One malformed field makes that call failed: a period is never half rendered. The parser checks every field the page
// uses and the §4.7 sums, so a chart can never disagree with its cards.
import { apiFetch } from '../api/client'
import { isHttpError } from '../api/errors'
import type { StatsDay, StatsResponse, StoredAnalysis, VerdictCounts } from '../api/types'
import { parseStored } from '../history/history'
import { getSnapshot as getSession, subscribe as subscribeSession } from '../session/session'
import { addDays, dayCount, isIsoDay, previousPeriod, type Period } from './period'

export type OverviewAnswer =
  | { readonly status: 'ready'; readonly current: StatsResponse; readonly previous: StatsResponse | null }
  | { readonly status: 'failed' }

const FAILED: OverviewAnswer = Object.freeze({ status: 'failed' })

// As the API writes it (api/routers/status.py utc_now_iso).
const UTC_SECOND = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/

// §4.7: awaiting_note.recent holds at most the 6 newest.
export const RECENT_AWAITING_MAX = 6

const VERDICTS = ['synthetic', 'uncertain', 'authentic'] as const

let generation = 0
let inFlight: Promise<OverviewAnswer | null> | null = null

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= 0
}

function isUtcTime(value: unknown): value is string {
  return typeof value === 'string' && UTC_SECOND.test(value) && !Number.isNaN(Date.parse(value))
}

function isShare(value: unknown): value is number {
  return typeof value === 'number' && value >= 0 && value <= 1
}

function parseCounts(value: unknown): VerdictCounts | null {
  if (!isRecord(value) || !VERDICTS.every((verdict) => isCount(value[verdict]))) return null
  return { synthetic: value.synthetic as number, uncertain: value.uncertain as number, authentic: value.authentic as number }
}

// One entry of `days`; `date` must be the expected day, so the list is complete, in order and has no gap.
function parseDay(value: unknown, date: string): StatsDay | null {
  if (!isRecord(value) || value.date !== date) return null
  const counts = parseCounts(value)
  const { total } = value
  if (counts === null || !isCount(total) || total !== counts.synthetic + counts.uncertain + counts.authentic) return null
  return { date, ...counts, total }
}

function parseAwaiting(value: unknown): StatsResponse['awaiting_note'] | null {
  if (!isRecord(value) || !isCount(value.total) || !Array.isArray(value.recent)) return null
  const { total, recent } = value
  if (recent.length > RECENT_AWAITING_MAX || recent.length > total || (recent.length === 0 && total > 0)) return null
  const items = recent.map(parseStored)
  // §4.7: synthetic or uncertain results with no note.
  const fits = (item: StoredAnalysis | null) => item !== null && item.analysis.prediction !== 'authentic' && item.note === null
  if (!items.every(fits)) return null
  return { total, recent: items as StoredAnalysis[] }
}

function parseMarker(value: unknown): StatsResponse['monitoring_marker'] | null {
  if (!isRecord(value)) return null
  const { deferral_on_fit: deferral, policy_version: policy, mock } = value
  if (!isShare(deferral) || typeof policy !== 'string' || policy === '' || typeof mock !== 'boolean') return null
  return { deferral_on_fit: deferral, policy_version: policy, mock }
}

// The §4.7 body, field by field, rebuilt so nothing unchecked reaches the page. `expected`: the dates asked for (B);
// the answer must be for exactly that period. Only uncertain_share and median_processing_ms may be null (api/schemas.py
// StatsResponse); the page shows "Not available" for that figure only.
export function parseStats(body: unknown, expected?: Period): StatsResponse | null {
  if (!isRecord(body)) return null
  const { from, to, time_zone: zone, generated_at: generatedAt, today, total } = body
  if (!isIsoDay(from) || !isIsoDay(to) || typeof zone !== 'string' || zone === '' || !isUtcTime(generatedAt)) return null
  if (expected !== undefined && (from !== expected.from || to !== expected.to)) return null
  const length = dayCount(from, to)
  if (length === null) return null

  // §4.7: today's date is the date of generated_at.
  if (!isRecord(today) || today.date !== generatedAt.slice(0, 10) || !isCount(today.total)) return null

  const counts = parseCounts(body.counts)
  if (!isCount(total) || counts === null || total !== counts.synthetic + counts.uncertain + counts.authentic) return null

  const { uncertain_share: share, median_processing_ms: median } = body
  if (share !== null && !isShare(share)) return null
  if (median !== null && !isCount(median)) return null

  // §4.7: every day of the period, zeros for empty days; their counts add up to the period's.
  if (!Array.isArray(body.days) || body.days.length !== length) return null
  const days: StatsDay[] = []
  let date: string | null = from
  for (const value of body.days as unknown[]) {
    const day = date === null ? null : parseDay(value, date)
    if (day === null) return null
    days.push(day)
    date = addDays(day.date, 1) // null only past 9999-12-31, i.e. after the last day of the period
  }
  if (!VERDICTS.every((verdict) => days.reduce((sum, day) => sum + day[verdict], 0) === counts[verdict])) return null

  const awaiting = parseAwaiting(body.awaiting_note)
  const marker = parseMarker(body.monitoring_marker)
  if (awaiting === null || marker === null) return null

  return {
    from,
    to,
    time_zone: zone,
    generated_at: generatedAt,
    today: { date: today.date as string, total: today.total },
    total,
    counts,
    uncertain_share: share,
    median_processing_ms: median,
    awaiting_note: awaiting,
    days,
    monitoring_marker: marker,
  }
}

type CallResult = StatsResponse | 'failed' | 'expired'

async function call(path: string, expected?: Period): Promise<CallResult> {
  try {
    return parseStats(await apiFetch<unknown>(path), expected) ?? 'failed'
  } catch (error) {
    return isHttpError(error) && error.status === 401 ? 'expired' : 'failed'
  }
}

async function runLoad(): Promise<OverviewAnswer | null> {
  const started = generation
  const current = await call('/api/stats')
  if (generation !== started || current === 'expired') return null
  if (current === 'failed') return FAILED

  const period = previousPeriod(current)
  const previous = period === null ? 'failed' : await call(`/api/stats?from=${period.from}&to=${period.to}`, period)
  if (generation !== started || previous === 'expired') return null
  return { status: 'ready', current, previous: previous === 'failed' ? null : previous }
}

// Concurrent calls share one load. Never rejects.
export function loadOverview(): Promise<OverviewAnswer | null> {
  if (inFlight) return inFlight
  const load = runLoad().finally(() => {
    if (inFlight === load) inFlight = null
  })
  inFlight = load
  return load
}

// Module level, as in history.ts: one subscription for the app's lifetime. No request on import.
subscribeSession(() => {
  if (getSession().status !== 'signedIn') {
    generation += 1
    inFlight = null
  }
})
