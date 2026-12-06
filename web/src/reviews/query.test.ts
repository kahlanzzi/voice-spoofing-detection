import { describe, expect, it } from 'vitest'
import { FLAGGED_VERDICTS, readReviewLocation, reviewHref } from './query'

describe('Flagged reviews location', () => {
  it('keeps only supported filters and fixes the verdict set', () => {
    expect(FLAGGED_VERDICTS).toEqual(['synthetic', 'uncertain'])
    expect(readReviewLocation('?status=reviewed&verdict=authentic&note=missing&from=2026-12-01&q=req_abc&page=2')).toEqual({
      status: 'reviewed', filters: { from: '2026-12-01', to: undefined, q: 'req_abc', page: 2, page_size: undefined },
    })
  })

  it('uses pending by default and creates shareable page links', () => {
    expect(readReviewLocation('?status=anything').status).toBe('pending')
    expect(reviewHref('pending')).toBe('/reviews')
    expect(reviewHref('reviewed', { q: 'req_abc', page: 2 })).toBe('/reviews?status=reviewed&q=req_abc&page=2')
  })
})
