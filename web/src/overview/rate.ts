// The S9 bottom row (Stage 18 Phase 2, step 5): the D67 Enterprise "Uncertain rate" and "Verdict distribution" cards
// (preview line 29 `.rowbottom`; renderOverview line 75), from GET /api/stats only.
//
// "Cannot decide" rate (decided with Malak on 5 Dec): the service's uncertain_share for the last 7 days (the ring) and
// for the previous 7 days (call B), each set against monitoring_marker.deferral_on_fit, labelled "Deferral rate on
// validation data" with its policy_version. No fixed 10 % target. The preview's line of 8 rolling 7-day shares would
// be shares computed in the browser from day counts (ADR 0008 §8: the app computes no figure), so the card compares
// the two shares the service gives instead. "Above" / "at or below" compares two service values; it is not a figure.
// A null share is "Not available" for that period only.
//
// Verdict distribution: the period's three counts as given. A bar's length is drawing geometry (count ÷ total of the
// same body), never shown as a number; the text beside it is the count itself.
import type { StatsResponse, Verdict } from '../api/types'
import { VERDICT_SHORT } from '../components/resultText'
import { formatCount, formatShare, NOT_AVAILABLE, periodName } from './figures'

export interface RateBar {
  readonly period: 'previous' | 'current'
  readonly name: string // "Previous 7 days"
  readonly share: number | null
  readonly value: string // "1.3%" or "Not available"
  readonly detail: string // "3 of 240 analyses"
}

export interface Rate {
  readonly ring: number | null // the last period's share, for the ring
  readonly ringText: string
  readonly bars: readonly RateBar[]
  readonly reference: number
  readonly referenceText: string // "9.9%"
  readonly policy: string
  readonly top: number // scale for the bars and the reference line, a round share
  readonly summary: string
}

export interface DistributionRow {
  readonly verdict: Verdict
  readonly label: string
  readonly count: number
  readonly value: string
  readonly fraction: number // geometry only
}

const ROUND_TOPS = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1]

function analyses(count: number): string {
  return `${formatCount(count)} ${count === 1 ? 'analysis' : 'analyses'}`
}

function bar(stats: StatsResponse, period: RateBar['period']): RateBar {
  return {
    period,
    name: periodName(stats, period === 'current' ? 'Last' : 'Previous'),
    share: stats.uncertain_share,
    value: formatShare(stats.uncertain_share) ?? NOT_AVAILABLE,
    detail: `${formatCount(stats.counts.uncertain)} of ${analyses(stats.total)}`,
  }
}

function comparison(item: RateBar, reference: number, referenceText: string): string {
  if (item.share === null) return `${item.name}: not available.`
  const side = item.share > reference ? 'above' : 'at or below'
  return `${item.name}: ${item.value} (${item.detail}), ${side} the deferral rate on validation data (${referenceText}).`
}

export function buildRate(current: StatsResponse, previous: StatsResponse | null): Rate {
  const bars = [...(previous === null ? [] : [bar(previous, 'previous')]), bar(current, 'current')]
  const { deferral_on_fit: reference, policy_version: policy } = current.monitoring_marker
  const referenceText = formatShare(reference)!
  const highest = Math.max(reference, ...bars.map((item) => item.share ?? 0))
  const top = ROUND_TOPS.find((candidate) => candidate >= highest) ?? 1
  const parts = [...bars].reverse().map((item) => comparison(item, reference, referenceText))
  if (previous === null) parts.push('The previous period is not available.')
  return {
    ring: current.uncertain_share,
    ringText: formatShare(current.uncertain_share) ?? NOT_AVAILABLE,
    bars,
    reference,
    referenceText,
    policy,
    top,
    summary: parts.join(' '),
  }
}

export function buildDistribution(current: StatsResponse): DistributionRow[] {
  const order: Verdict[] = ['authentic', 'uncertain', 'synthetic'] // the preview's order
  return order.map((verdict) => {
    const count = current.counts[verdict]
    return {
      verdict,
      label: VERDICT_SHORT[verdict],
      count,
      value: formatCount(count),
      fraction: current.total === 0 ? 0 : count / current.total,
    }
  })
}
