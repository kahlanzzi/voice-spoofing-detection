// The S9 figures as text (Stage 18 Phase 2, step 2), laid out as the approved D67 Enterprise Overview
// (docs/design/voicecheck-enterprise-d67.html line 29 and renderOverview, line 75; HANDOFF-v3 §4 "keep the Enterprise
// card/chart layout, but render only fields actually returned"):
//   - four stat cards: total analyses (with the previous period's total, call B, as its footer: "N in the previous
//     7 days") and one card per verdict;
//   - one line of figures under the page heading for what the preview has no place for and decision A keeps: today,
//     the median processing time and the time the figures were computed.
//
// Every number is the service's (ADR 0008 §8, api_design §4.7). The preview's "12% of recent analyses" under each
// verdict would be a share computed in the browser, so a verdict card says "of 223 analyses" instead; only the
// "Cannot decide" card shows a share, the service's own uncertain_share. A null figure is "Not available" for that
// figure only. Verdict words and colours are the shipped app's (components/resultText.ts VERDICT_SHORT, the --syn /
// --unc / --auth tokens), not the preview's "Synthetic / Uncertain / Authentic" (HANDOFF §8 content rules).
import type { StatsResponse, Verdict } from '../api/types'
import { VERDICT_SHORT } from '../components/resultText'
import { formatCheckedAt } from '../status/checkedAt'
import { dayCount, formatPeriod } from './period'

export const NOT_AVAILABLE = 'Not available'

export interface StatCard {
  readonly key: 'total' | Verdict
  readonly label: string
  readonly value: string
  readonly footer: string | null
}

export interface MetaFigure {
  readonly key: 'today' | 'median' | 'asOf'
  readonly label: string
  readonly value: string // "Not available" when the service gave null
}

const COUNT = new Intl.NumberFormat('en-GB')
const SHARE = new Intl.NumberFormat('en-GB', { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 })
const SECONDS = new Intl.NumberFormat('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export function formatCount(value: number): string {
  return COUNT.format(value)
}

export function formatShare(value: number | null): string | null {
  return value === null ? null : SHARE.format(value)
}

export function formatMedian(ms: number | null): string | null {
  return ms === null ? null : `${SECONDS.format(ms / 1000)} s`
}

export function periodName(stats: Pick<StatsResponse, 'from' | 'to'>, which: 'Last' | 'Previous'): string {
  const days = dayCount(stats.from, stats.to)!
  return `${which} ${days} ${days === 1 ? 'day' : 'days'}`
}

function analyses(total: number): string {
  return `${formatCount(total)} ${total === 1 ? 'analysis' : 'analyses'}`
}

export function statCards(current: StatsResponse, previous: StatsResponse | null): StatCard[] {
  const share = formatShare(current.uncertain_share)
  const ofTotal = `of ${analyses(current.total)}`
  return [
    {
      key: 'total',
      label: 'Total analyses',
      value: formatCount(current.total),
      // The preview's "N in the previous 7 days"; nothing when B failed (the period line says so once).
      footer: previous === null ? null : `${formatCount(previous.total)} in the ${periodName(previous, 'Previous').toLowerCase()}`,
    },
    { key: 'synthetic', label: VERDICT_SHORT.synthetic, value: formatCount(current.counts.synthetic), footer: ofTotal },
    {
      key: 'uncertain',
      label: VERDICT_SHORT.uncertain,
      value: formatCount(current.counts.uncertain),
      footer: share === null ? `Share of analyses: ${NOT_AVAILABLE.toLowerCase()}` : `${share} of analyses`,
    },
    { key: 'authentic', label: VERDICT_SHORT.authentic, value: formatCount(current.counts.authentic), footer: ofTotal },
  ]
}

export function metaFigures(current: StatsResponse): MetaFigure[] {
  return [
    {
      key: 'today',
      label: `Today (${formatPeriod({ from: current.today.date, to: current.today.date })}, ${current.time_zone} day)`,
      value: analyses(current.today.total),
    },
    { key: 'median', label: 'Median processing time', value: formatMedian(current.median_processing_ms) ?? NOT_AVAILABLE },
    { key: 'asOf', label: 'Figures as of', value: formatCheckedAt(current.generated_at) },
  ]
}
