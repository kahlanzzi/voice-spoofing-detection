// The S9 "Analysis activity" chart data (Stage 18 Phase 2, step 4): the D67 Enterprise card (preview line 29
// `Analysis activity`, renderOverview line 75), one bar per day, built only from the service's `days` (§4.7):
//   - previous period (call B) then current period (call A): 14 days when B answered, A's 7 alone when it did not
//     (decided with Malak on 5 Dec: B gives the first half of the 14-day chart);
//   - a bar is the day's `total` as the service gives it; its verdict counts are in the bar's label and in the table;
//   - the summary sentence (HANDOFF §7 "Charts: summary sentence") quotes the two period totals as the service gives
//     them (never a 14-day sum computed here) and the busiest day (a choice among given values, not a new figure);
//   - the vertical scale is drawing geometry only: a round top value (scaleTop, 4 steps) at or above the busiest day.
import type { StatsDay, StatsResponse } from '../api/types'
import { formatCount, periodName } from './figures'
import { formatPeriod } from './period'

export interface ActivityDay {
  readonly date: string
  readonly period: 'previous' | 'current'
  readonly today: boolean
  readonly total: number
  readonly synthetic: number
  readonly uncertain: number
  readonly authentic: number
  readonly axisLabel: string // day of the month, or "Today"
  readonly dayName: string // "5 Dec 2026", plus "(today, UTC day)" on today
  readonly label: string // full text for the bar and the table row
}

export interface Activity {
  readonly days: readonly ActivityDay[]
  readonly range: string // "22 Nov – 5 Dec 2026"
  readonly badge: string // "14 days"
  readonly summary: string
  readonly top: number // the scale's top value
  readonly ticks: readonly number[] // top first, down to 0
}

const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
const DAY_SHORT = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })

function utc(date: string): Date {
  const [year, month, day] = date.split('-').map(Number) as [number, number, number]
  const value = new Date(0)
  value.setUTCFullYear(year, month - 1, day)
  return value
}

function analyses(count: number): string {
  return `${formatCount(count)} ${count === 1 ? 'analysis' : 'analyses'}`
}

// The smallest round whole-number step (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8 × 10^k) whose 4 steps reach `max`; at least 1.
// Finer than 1/2/5 so the highest bar fills most of the height (a busiest day of 9 gets 12, not 20).
const FACTORS = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]

export function scaleTop(max: number): { top: number; ticks: number[] } {
  let step = 1
  if (max > 4) {
    const raw = max / 4
    const power = 10 ** Math.floor(Math.log10(raw))
    step = FACTORS.map((factor) => factor * power).find((candidate) => Number.isInteger(candidate) && candidate >= raw)!
  }
  const top = step * 4
  return { top, ticks: [4, 3, 2, 1, 0].map((index) => index * step) }
}

function toDay(day: StatsDay, period: ActivityDay['period'], todayDate: string, zone: string): ActivityDay {
  const today = day.date === todayDate
  const dayName = `${DAY.format(utc(day.date))}${today ? ` (today, ${zone} day)` : ''}`
  const split = `${formatCount(day.synthetic)} likely synthetic, ${formatCount(day.uncertain)} cannot decide, ${formatCount(day.authentic)} likely authentic`
  return {
    date: day.date,
    period,
    today,
    total: day.total,
    synthetic: day.synthetic,
    uncertain: day.uncertain,
    authentic: day.authentic,
    axisLabel: today ? 'Today' : String(utc(day.date).getUTCDate()),
    dayName,
    label: `${dayName}: ${analyses(day.total)}; ${split}`,
  }
}

export function buildActivity(current: StatsResponse, previous: StatsResponse | null): Activity {
  const todayDate = current.today.date
  const zone = current.time_zone
  const days = [
    ...(previous?.days.map((day) => toDay(day, 'previous', todayDate, zone)) ?? []),
    ...current.days.map((day) => toDay(day, 'current', todayDate, zone)),
  ]
  const busiest = days.reduce((best, day) => (day.total > best.total ? day : best), days[0]!)
  const { top, ticks } = scaleTop(busiest.total)
  const first = previous ?? current
  const totals =
    previous === null
      ? `${periodName(current, 'Last')}: ${analyses(current.total)} (the previous period is not available).`
      : `${periodName(previous, 'Previous')}: ${analyses(previous.total)}; ${periodName(current, 'Last').toLowerCase()}: ${analyses(current.total)}.`
  return {
    days,
    range: formatPeriod({ from: first.from, to: current.to }),
    badge: `${days.length} ${days.length === 1 ? 'day' : 'days'}`,
    summary: `${totals} Busiest day: ${DAY_SHORT.format(utc(busiest.date))} (${analyses(busiest.total)}). Days counted in ${zone}.`,
    top,
    ticks,
  }
}
