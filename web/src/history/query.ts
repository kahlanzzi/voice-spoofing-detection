import type { HistoryQuery, Verdict } from '../api/types'

export const HISTORY_VERDICTS: Verdict[] = ['synthetic', 'uncertain', 'authentic']
function day(value: string | null): string | undefined {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return undefined
  const timestamp = Date.parse(value)
  return Number.isFinite(timestamp) && new Date(timestamp).toISOString().slice(0, 10) === value ? value : undefined
}
export function readHistoryQuery(search: string): HistoryQuery {
  const params = new URLSearchParams(search)
  const query: HistoryQuery = {}
  const verdict = HISTORY_VERDICTS.filter((v) => params.getAll('verdict').includes(v))
  if (verdict.length) query.verdict = verdict
  const note = params.get('note')
  if (note === 'missing' || note === 'present') query.note = note
  const from = day(params.get('from')); const to = day(params.get('to'))
  if (from) query.from = from
  if (to) query.to = to
  const q = params.get('q')?.trim()
  if (q) query.q = q
  for (const key of ['page', 'page_size'] as const) {
    const n = Number(params.get(key))
    if (Number.isSafeInteger(n) && n > 0 && (key !== 'page_size' || n <= 50)) query[key] = n
  }
  return query
}
