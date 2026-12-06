import { describe, expect, it } from 'vitest'
import { historySearch } from './history'
import { readHistoryQuery } from './query'

describe('History URL contract', () => {
  it('round trips combined filters and pagination', () => {
    const query = { verdict: ['synthetic', 'uncertain'] as const, note: 'missing' as const, q: 'req_abc', from: '2026-12-01', to: '2026-12-05', page: 3, page_size: 25 }
    expect(readHistoryQuery(historySearch({ ...query, verdict: [...query.verdict] }))).toEqual(query)
  })
  it('does not forward unknown parameters, malformed dates or invalid page values', () => {
    expect(readHistoryQuery('?note=other&verdict=bad&from=2026-02-30&to=yesterday&page=-1&page_size=100&secret=x')).toEqual({})
  })
  it('deduplicates verdicts and preserves a literal request-ID search', () => {
    expect(readHistoryQuery('?verdict=synthetic&verdict=synthetic&q=%25_%2B')).toEqual({ verdict: ['synthetic'], q: '%_+' })
  })
  it('omits empty parameters and allows both note presence filters', () => {
    expect(historySearch({})).toBe('')
    expect(historySearch({ note: 'present' })).toBe('note=present')
    expect(readHistoryQuery('?note=missing')).toEqual({ note: 'missing' })
  })
})
