import { describe, expect, it } from 'vitest'
import type { StatsDay, StatsResponse } from '../api/types'
import { buildActivity, scaleTop } from './activity'

const DATES_A = ['2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05']
const DATES_B = ['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-11-28']

function day(date: string, synthetic: number, uncertain: number, authentic: number): StatsDay {
  return { date, synthetic, uncertain, authentic, total: synthetic + uncertain + authentic }
}

function stats(dates: string[], perDay: (index: number) => [number, number, number], total: number): StatsResponse {
  return {
    from: dates[0]!,
    to: dates[dates.length - 1]!,
    time_zone: 'UTC',
    generated_at: '2026-12-05T09:14:05Z',
    today: { date: '2026-12-05', total: 0 },
    total, // as the service gives it: the chart quotes it, never re-sums the days
    counts: { synthetic: 0, uncertain: 0, authentic: 0 },
    uncertain_share: null,
    median_processing_ms: null,
    awaiting_note: { total: 0, recent: [] },
    days: dates.map((date, index) => day(date, ...perDay(index))),
    monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'risk-v1', mock: true },
  }
}

const A = stats(DATES_A, (index) => (index === 4 ? [2, 1, 38] : [1, 0, 3]), 223)
const B = stats(DATES_B, () => [0, 1, 4], 188)

describe('scaleTop: a round top with 4 steps, at or above the busiest day', () => {
  it.each([
    [0, 4, [4, 3, 2, 1, 0]],
    [3, 4, [4, 3, 2, 1, 0]],
    [4, 4, [4, 3, 2, 1, 0]],
    [5, 8, [8, 6, 4, 2, 0]],
    [9, 12, [12, 9, 6, 3, 0]],
    [41, 60, [60, 45, 30, 15, 0]],
    [100, 100, [100, 75, 50, 25, 0]],
    [223, 240, [240, 180, 120, 60, 0]],
  ])('busiest %d → top %d', (max, top, ticks) => {
    expect(scaleTop(max)).toEqual({ top, ticks })
  })

  it('every tick is a whole number and the top is never below the busiest day', () => {
    for (let max = 0; max <= 2000; max += 7) {
      const { top, ticks } = scaleTop(max)
      expect(top).toBeGreaterThanOrEqual(max)
      expect(ticks.every(Number.isInteger)).toBe(true)
    }
  })
})

describe('buildActivity', () => {
  it('14 days: the previous period first, then the current one, in the service order', () => {
    const activity = buildActivity(A, B)
    expect(activity.days.map((entry) => entry.date)).toEqual([...DATES_B, ...DATES_A])
    expect(activity.days.map((entry) => entry.period)).toEqual([...Array(7).fill('previous'), ...Array(7).fill('current')])
    expect(activity.badge).toBe('14 days')
    expect(activity.range).toBe('22 Nov – 5 Dec 2026')
  })

  it('a bar is the service total of its day; its label gives the date and the three counts', () => {
    const busiest = buildActivity(A, B).days[11]!
    expect(busiest.total).toBe(41)
    expect(busiest.dayName).toBe('3 Dec 2026')
    expect(busiest.label).toBe('3 Dec 2026: 41 analyses; 2 likely synthetic, 1 cannot decide, 38 likely authentic')
    expect(busiest.axisLabel).toBe('3')
  })

  it('today: marked, "Today" on the axis, and named in its label with the API zone', () => {
    const last = buildActivity(A, B).days.at(-1)!
    expect(last.today).toBe(true)
    expect(last.axisLabel).toBe('Today')
    expect(last.label.startsWith('5 Dec 2026 (today, UTC day): 4 analyses;')).toBe(true)
    expect(buildActivity(A, B).days.filter((entry) => entry.today)).toHaveLength(1)
  })

  it('the summary quotes the two service totals (no 14-day sum) and the busiest day', () => {
    expect(buildActivity(A, B).summary).toBe(
      'Previous 7 days: 188 analyses; last 7 days: 223 analyses. Busiest day: 3 Dec (41 analyses). Days counted in UTC.',
    )
  })

  it('no previous period: the current 7 days alone, and the summary says why', () => {
    const activity = buildActivity(A, null)
    expect(activity.days.map((entry) => entry.date)).toEqual(DATES_A)
    expect(activity.badge).toBe('7 days')
    expect(activity.range).toBe('29 Nov – 5 Dec 2026')
    expect(activity.summary).toBe('Last 7 days: 223 analyses (the previous period is not available). Busiest day: 3 Dec (41 analyses). Days counted in UTC.')
  })

  it('a tie for the busiest day names the earliest', () => {
    const flat = stats(DATES_A, () => [0, 0, 2], 14)
    expect(buildActivity(flat, null).summary).toContain('Busiest day: 29 Nov (2 analyses)')
  })

  it('the scale follows the busiest day of all 14', () => {
    const peakInB = stats(DATES_B, (index) => (index === 0 ? [0, 0, 90] : [0, 0, 1]), 96)
    expect(buildActivity(A, peakInB).top).toBe(100)
  })
})
