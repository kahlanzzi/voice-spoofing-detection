import type { HistoryQuery, Verdict } from '../api/types'
import { readHistoryQuery } from '../history/query'

export type ReviewStatus = 'pending' | 'reviewed'
export type ReviewFilters = Pick<HistoryQuery, 'from' | 'to' | 'q' | 'page' | 'page_size'>
export const FLAGGED_VERDICTS: Verdict[] = ['synthetic', 'uncertain']

export function readReviewLocation(search: string): { status: ReviewStatus; filters: ReviewFilters } {
  const status = new URLSearchParams(search).get('status') === 'reviewed' ? 'reviewed' : 'pending'
  const { from, to, q, page, page_size } = readHistoryQuery(search)
  return { status, filters: { from, to, q, page, page_size } }
}

export function reviewHref(status: ReviewStatus, filters: ReviewFilters = {}): string {
  const params = new URLSearchParams()
  if (status === 'reviewed') params.set('status', 'reviewed')
  for (const key of ['from', 'to', 'q', 'page', 'page_size'] as const) {
    const value = filters[key]
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  return `/reviews${params.size ? `?${params}` : ''}`
}
