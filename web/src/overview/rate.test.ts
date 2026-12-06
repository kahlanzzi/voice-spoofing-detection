import { describe, expect, it } from 'vitest'
import type { StatsResponse } from '../api/types'
import { buildDistribution, buildRate } from './rate'

function stats(fields: Partial<StatsResponse> = {}): StatsResponse {
  return {
    from: '2026-11-29',
    to: '2026-12-05',
    time_zone: 'UTC',
    generated_at: '2026-12-05T09:14:05Z',
    today: { date: '2026-12-05', total: 12 },
    total: 240,
    counts: { synthetic: 10, uncertain: 3, authentic: 227 },
    uncertain_share: 0.0125,
    median_processing_ms: 840,
    awaiting_note: { total: 0, recent: [] },
    days: [],
    monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'risk-v1', mock: true },
    ...fields,
  }
}

const PREVIOUS = stats({ from: '2026-11-22', to: '2026-11-28', total: 205, counts: { synthetic: 2, uncertain: 25, authentic: 178 }, uncertain_share: 0.122 })

describe('buildRate', () => {
  it('the ring is the service share of the last period; the bars are previous then last, as given', () => {
    const rate = buildRate(stats(), PREVIOUS)
    expect(rate.ring).toBe(0.0125)
    expect(rate.ringText).toBe('1.3%')
    expect(rate.bars.map((bar) => [bar.name, bar.value, bar.detail])).toEqual([
      ['Previous 7 days', '12.2%', '25 of 205 analyses'],
      ['Last 7 days', '1.3%', '3 of 240 analyses'],
    ])
  })

  it('the reference is deferral_on_fit with its policy version, never a constant', () => {
    const rate = buildRate(stats({ monitoring_marker: { deferral_on_fit: 0.0421, policy_version: 'risk-v2', mock: false } }), null)
    expect([rate.reference, rate.referenceText, rate.policy]).toEqual([0.0421, '4.2%', 'risk-v2'])
  })

  it('the summary compares each service share with the reference, last period first', () => {
    expect(buildRate(stats(), PREVIOUS).summary).toBe(
      'Last 7 days: 1.3% (3 of 240 analyses), at or below the deferral rate on validation data (9.9%). ' +
        'Previous 7 days: 12.2% (25 of 205 analyses), above the deferral rate on validation data (9.9%).',
    )
  })

  it('no previous period: one bar, and the summary says so', () => {
    const rate = buildRate(stats(), null)
    expect(rate.bars.map((bar) => bar.period)).toEqual(['current'])
    expect(rate.summary.endsWith('The previous period is not available.')).toBe(true)
  })

  it('a null share is "Not available" for that period only', () => {
    const rate = buildRate(stats(), { ...PREVIOUS, uncertain_share: null })
    expect(rate.bars[0]!.value).toBe('Not available')
    expect(rate.bars[1]!.value).toBe('1.3%')
    expect(rate.summary).toContain('Previous 7 days: not available.')
    expect(buildRate(stats({ uncertain_share: null }), null).ringText).toBe('Not available')
  })

  it('the scale top is a round share at or above the reference and both shares', () => {
    expect(buildRate(stats(), PREVIOUS).top).toBe(0.15)
    expect(buildRate(stats({ uncertain_share: 0.01 }), null).top).toBe(0.1)
    expect(buildRate(stats({ uncertain_share: 0.6 }), null).top).toBe(0.75)
  })
})

describe('buildDistribution', () => {
  it('the three service counts in the preview order, with the app verdict words', () => {
    expect(buildDistribution(stats()).map((row) => [row.label, row.value])).toEqual([
      ['Likely authentic', '227'],
      ['Cannot decide', '3'],
      ['Likely synthetic', '10'],
    ])
  })

  it('bar lengths are geometry from the same body; total 0 gives empty bars', () => {
    expect(buildDistribution(stats()).map((row) => row.fraction)).toEqual([227 / 240, 3 / 240, 10 / 240])
    const empty = stats({ total: 0, counts: { synthetic: 0, uncertain: 0, authentic: 0 } })
    expect(buildDistribution(empty).every((row) => row.fraction === 0)).toBe(true)
  })
})
