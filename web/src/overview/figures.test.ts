import { describe, expect, it, vi } from 'vitest'

// A zone behind UTC for the as-of time (09:14Z is 01:14 there), set before the formatter is built.
vi.hoisted(() => {
  vi.stubEnv('TZ', 'America/Los_Angeles')
})
import type { StatsResponse } from '../api/types'
import { formatCount, formatMedian, formatShare, metaFigures, periodName, statCards } from './figures'

function stats(fields: Partial<StatsResponse> = {}): StatsResponse {
  return {
    from: '2026-11-29',
    to: '2026-12-05',
    time_zone: 'UTC',
    generated_at: '2026-12-05T09:14:05Z',
    today: { date: '2026-12-05', total: 12 },
    total: 1214,
    counts: { synthetic: 41, uncertain: 101, authentic: 1072 },
    uncertain_share: 0.0832,
    median_processing_ms: 840,
    awaiting_note: { total: 18, recent: [] },
    days: [],
    monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'risk-v1', mock: true },
    ...fields,
  }
}

const PREVIOUS = stats({ from: '2026-11-22', to: '2026-11-28', total: 980, uncertain_share: 0.1075, median_processing_ms: 1005, awaiting_note: { total: 4, recent: [] } })

describe('formats', () => {
  it.each([
    [0, '0'],
    [12, '12'],
    [1234567, '1,234,567'],
  ])('count %d → %s', (value, expected) => {
    expect(formatCount(value)).toBe(expected)
  })

  it.each<[number | null, string | null]>([
    [0.0832, '8.3%'],
    [0, '0.0%'],
    [1, '100.0%'],
    [0.0005, '0.1%'],
    [null, null],
  ])('share %s → %s', (value, expected) => {
    expect(formatShare(value)).toBe(expected)
  })

  it.each<[number | null, string | null]>([
    [840, '0.84 s'],
    [0, '0.00 s'],
    [1005, '1.01 s'],
    [123456, '123.46 s'],
    [null, null],
  ])('median %s ms → %s', (value, expected) => {
    expect(formatMedian(value)).toBe(expected)
  })

  it('names a period by its length', () => {
    expect(periodName(stats(), 'Last')).toBe('Last 7 days')
    expect(periodName({ from: '2026-12-05', to: '2026-12-05' }, 'Previous')).toBe('Previous 1 day')
  })
})

describe('statCards: the four Enterprise cards', () => {
  it('total, then one card per verdict in the preview order, with the service counts and the app verdict words', () => {
    expect(statCards(stats(), PREVIOUS).map((card) => [card.key, card.label, card.value, card.footer])).toEqual([
      ['total', 'Total analyses', '1,214', '980 in the previous 7 days'],
      ['synthetic', 'Likely synthetic', '41', 'of 1,214 analyses'],
      ['uncertain', 'Cannot decide', '101', '8.3% of analyses'],
      ['authentic', 'Likely authentic', '1,072', 'of 1,214 analyses'],
    ])
  })

  it('no previous period → no footer on Total; the others are unchanged', () => {
    const cards = statCards(stats(), null)
    expect(cards[0]!.footer).toBeNull()
    expect(cards.slice(1).every((card) => card.footer !== null)).toBe(true)
  })

  it('uncertain_share null → the share says not available; the counts stay', () => {
    const cards = statCards(stats({ uncertain_share: null }), PREVIOUS)
    expect(cards[2]!.footer).toBe('Share of analyses: not available')
    expect(cards[2]!.value).toBe('101')
  })

  it('no footer is a share computed here: only the uncertain card has a %, and it is the service figure', () => {
    const cards = statCards(stats({ uncertain_share: 0.5 }), PREVIOUS)
    expect(cards.filter((card) => card.footer?.includes('%')).map((card) => card.footer)).toEqual(['50.0% of analyses'])
  })

  it('one analysis is singular', () => {
    const one = stats({ total: 1, counts: { synthetic: 1, uncertain: 0, authentic: 0 } })
    expect(statCards(one, null)[1]!.footer).toBe('of 1 analysis')
  })
})

describe('metaFigures: the line under the heading', () => {
  it('today with its UTC day, the median, and generated_at in the browser zone', () => {
    expect(metaFigures(stats()).map((figure) => [figure.label, figure.value])).toEqual([
      ['Today (5 Dec 2026, UTC day)', '12 analyses'],
      ['Median processing time', '0.84 s'],
      ['Figures as of', '5 Dec 2026, 01:14 UTC-08:00'],
    ])
  })

  it('median null → Not available for that figure only', () => {
    expect(metaFigures(stats({ median_processing_ms: null })).map((figure) => figure.value)).toEqual(['12 analyses', 'Not available', '5 Dec 2026, 01:14 UTC-08:00'])
  })

  it('the today label names the API time zone', () => {
    expect(metaFigures(stats({ time_zone: 'Africa/Tunis' }))[0]!.label).toBe('Today (5 Dec 2026, Africa/Tunis day)')
  })
})
