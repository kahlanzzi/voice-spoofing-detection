// The day arithmetic behind S9 Overview (Stage 18 Phase 2, step 1). Only calendar days, never times: a period is two
// YYYY-MM-DD dates in the API's own day count (`time_zone`, UTC for now: docs/api_design.md §4.7, open decision 6), so
// every step here runs on UTC midnights and the browser's time zone never enters. The browser does not decide which
// day is today: the current period is the one the API returns for a GET with no dates (§4.7 default: the last 7 days,
// including today), and the previous period is derived from it here (decided with Malak, 5 Dec).
//
// No Date.UTC: it maps the years 0 to 99 to 1900 to 1999. setUTCFullYear does not. No toISOString: it gives a
// six-digit year with a sign outside 0000-9999, which is not a §2 date.
import type { IsoDate } from '../api/types'

export interface Period {
  readonly from: IsoDate
  readonly to: IsoDate
}

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/
const DAY_MS = 86_400_000

// The UTC midnight of a real YYYY-MM-DD date, or null (2026-02-30 is not a date).
function midnight(iso: string): Date | null {
  if (!ISO_DAY.test(iso)) return null
  const [year, month, day] = iso.split('-').map(Number) as [number, number, number]
  const date = new Date(0)
  date.setUTCFullYear(year, month - 1, day)
  const real = date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
  return real ? date : null
}

function isoOf(date: Date): IsoDate | null {
  const year = date.getUTCFullYear()
  if (year < 0 || year > 9999) return null
  const pad = (value: number, width: number) => String(value).padStart(width, '0')
  return `${pad(year, 4)}-${pad(date.getUTCMonth() + 1, 2)}-${pad(date.getUTCDate(), 2)}`
}

export function isIsoDay(value: unknown): value is IsoDate {
  return typeof value === 'string' && midnight(value) !== null
}

// The date `days` days after `iso` (before it if negative); null if `iso` is not a date or the answer leaves 0000-9999.
export function addDays(iso: IsoDate, days: number): IsoDate | null {
  const date = midnight(iso)
  if (date === null) return null
  date.setUTCDate(date.getUTCDate() + days)
  return isoOf(date)
}

// The number of days from `from` to `to`, both included; null if either is not a date or `to` is before `from`.
export function dayCount(from: IsoDate, to: IsoDate): number | null {
  const first = midnight(from)
  const last = midnight(to)
  if (first === null || last === null || last < first) return null
  return Math.round((last.getTime() - first.getTime()) / DAY_MS) + 1
}

// The period of the same length that ends the day before `period` starts: 2026-11-29..2026-12-05 gives
// 2026-11-22..2026-11-28. Null if `period` is not a period or the answer would start before 0000-01-01.
export function previousPeriod(period: Period): Period | null {
  const length = dayCount(period.from, period.to)
  if (length === null) return null
  const from = addDays(period.from, -length)
  const to = addDays(period.from, -1)
  return from === null || to === null ? null : { from, to }
}

// en-GB as in the rest of the app (history/analyzedAt.ts), read in UTC because the dates are UTC midnights.
const DAY_MONTH = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })

// "29 Nov – 5 Dec 2026"; the first year is written only when the years differ ("29 Dec 2025 – 4 Jan 2026"). One day
// is one date. The caller passes a parsed period, so both dates are real.
export function formatPeriod(period: Period): string {
  const first = midnight(period.from)!
  const last = midnight(period.to)!
  const end = `${DAY_MONTH.format(last)} ${last.getUTCFullYear()}`
  if (period.from === period.to) return end
  const sameYear = first.getUTCFullYear() === last.getUTCFullYear()
  return `${DAY_MONTH.format(first)}${sameYear ? '' : ` ${first.getUTCFullYear()}`} – ${end}`
}
