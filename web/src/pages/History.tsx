// D67 Enterprise History. URL holds filters/page; server supplies items, totals and counts.
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate, useNavigationType } from 'react-router'
import type { HistoryQuery, HistoryResponse } from '../api/types'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { isMockResult, VERDICT_SHORT } from '../components/resultText'
import VerdictPill from '../components/VerdictPill'
import { formatAnalyzedAt, timeZoneLabel } from '../history/analyzedAt'
import { historySearch, loadHistoryPage } from '../history/history'
import { HISTORY_VERDICTS, readHistoryQuery } from '../history/query'
import { useNewAnalysis } from '../shell/useNewAnalysis'
import './History.css'

const scrollPositions = new Map<string, number>()
const resultCount = (n: number) => `${n} ${n === 1 ? 'result' : 'results'}`
const href = (query: HistoryQuery) => `/history${historySearch(query) ? `?${historySearch(query)}` : ''}`

function Filters({ query, counts }: { query: HistoryQuery; counts?: HistoryResponse['counts'] }) {
  const [draft, setDraft] = useState(query)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  function apply(event: FormEvent) {
    event.preventDefault()
    if (draft.from && draft.to && draft.from > draft.to) { setError('From must be on or before To.'); return }
    void navigate(href({ ...draft, q: draft.q?.trim() || undefined, page: undefined }))
  }
  return <form className="history-tools panel panel-pad" aria-label="History filters" onSubmit={apply}>
    <div className="history-search-row">
      <label className="field">Search request ID<input className="input mono" value={draft.q ?? ''} onChange={(e) => setDraft({ ...draft, q: e.target.value })} placeholder="Part of a request ID" /></label>
      <label className="field">Analyst note<select className="input" value={draft.note ?? ''} onChange={(e) => setDraft({ ...draft, note: e.target.value === 'missing' || e.target.value === 'present' ? e.target.value : undefined })}><option value="">All notes</option><option value="missing">Missing note</option><option value="present">Has note</option></select></label>
      <label className="field">From (UTC)<input className="input" type="date" value={draft.from ?? ''} onChange={(e) => setDraft({ ...draft, from: e.target.value || undefined })} /></label>
      <label className="field">To (UTC)<input className="input" type="date" value={draft.to ?? ''} onChange={(e) => setDraft({ ...draft, to: e.target.value || undefined })} /></label>
    </div>
    <div className="history-filter-bottom">
      <fieldset className="history-verdict-filters"><legend>Verdict</legend>{HISTORY_VERDICTS.map((verdict) => <label key={verdict}><input type="checkbox" checked={draft.verdict?.includes(verdict) ?? false} onChange={(e) => setDraft({ ...draft, verdict: HISTORY_VERDICTS.filter((v) => v === verdict ? e.target.checked : draft.verdict?.includes(v)) })} />{VERDICT_SHORT[verdict]}{counts && <span className="tag num">{counts[verdict]}</span>}</label>)}</fieldset>
      <div className="actions"><Button variant="primary" type="submit">Apply filters</Button><Link className="btn btn-quiet" to="/history">Clear filters</Link></div>
    </div>
    {error && <p role="alert" className="input-error small">{error}</p>}
  </form>
}

function Rows({ body, query, returnTo }: { body: HistoryResponse; query: HistoryQuery; returnTo: string }) {
  const { items, page, page_size: pageSize, total } = body
  return <div className="panel history-results">
    <div className="table-wrap"><table className="data stack-sm"><caption className="sr">Stored analysis results, newest first.</caption>
      <thead><tr><th scope="col">Analyzed (local time)</th><th scope="col">Request ID</th><th scope="col">Verdict · risk</th><th scope="col">Analyst note</th></tr></thead>
      <tbody>{items.map(({ analysis, created_at: created, note }) => <tr key={analysis.request_id}>
        <td data-label="Analyzed"><time dateTime={created}>{formatAnalyzedAt(created)} <span className="muted">{timeZoneLabel(created)}</span></time></td>
        <td data-label="Request ID"><Link className="history-id mono" to={`/history/${analysis.request_id}`} state={{ returnTo }} onClick={() => scrollPositions.set(returnTo.slice('/history'.length), window.scrollY)}>{analysis.request_id}</Link></td>
        <td data-label="Verdict · risk"><span className="history-verdict"><VerdictPill prediction={analysis.prediction} risk={analysis.risk_level} />{isMockResult(analysis) && <span className="tag tag-demo">Mock result</span>}</span></td>
        <td data-label="Analyst note">{note ? <span className="history-note"><Icon name="check" size={14} />Present</span> : <span className="muted">None</span>}</td>
      </tr>)}</tbody></table></div>
    <div className="history-showing"><p>{`Showing ${items.length ? (page - 1) * pageSize + 1 : 0}–${items.length ? (page - 1) * pageSize + items.length : 0} of ${total}`}</p>
      <nav className="actions" aria-label="History pages">{page > 1 ? <Link className="btn btn-quiet" to={href({ ...query, page: page - 1 })}>Previous</Link> : <span className="small muted">Previous</span>}<span className="small mono">Page {page}</span>{page * pageSize < total ? <Link className="btn btn-quiet" to={href({ ...query, page: page + 1 })}>Next</Link> : <span className="small muted">Next</span>}</nav>
    </div>
  </div>
}

export default function History() {
  const location = useLocation()
  const navigationType = useNavigationType()
  const query = useMemo(() => readHistoryQuery(location.search), [location.search])
  const restoreY = useMemo(() => scrollPositions.get(location.search) ?? 0, [location.search])
  const [answer, setAnswer] = useState<{ key: string; body: HistoryResponse | 'failed' } | null>(null)
  const [attempt, setAttempt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)
  const newAnalysis = useNewAnalysis()
  const key = `${location.search}|${attempt}`
  const body = answer?.key === key ? answer.body : null
  const filtered = Boolean(query.verdict?.length || query.q || query.from || query.to || query.note)
  useEffect(() => {
    let here = true
    void loadHistoryPage(query).then((result) => { if (here && result !== null) setAnswer({ key, body: result }) })
    return () => { here = false }
  }, [key, query])
  useLayoutEffect(() => {
    if (!body || body === 'failed') return
    // Save while this page is visible; unmount cleanup can run after its content has
    // gone and the browser has already clamped scrollY to the next page's height.
    function remember() {
      scrollPositions.set(location.search, window.scrollY)
      if (scrollPositions.size > 30) scrollPositions.delete(scrollPositions.keys().next().value!)
    }
    window.addEventListener('scroll', remember, { passive: true })
    return () => window.removeEventListener('scroll', remember)
  }, [location.search, body])
  useLayoutEffect(() => { if (body && body !== 'failed' && navigationType === 'POP') window.scrollTo(0, restoreY) }, [body, navigationType, restoreY])
  function retry() { heading.current?.focus(); setAttempt((n) => n + 1) }
  const ready = body !== null && body !== 'failed' ? body : null
  return <>
    <div className="sr" aria-live="polite" aria-atomic="true" id="history-announcer">{ready && `History loaded. ${resultCount(ready.total)}.`}</div>
    <div className="page-head"><div><h1 tabIndex={-1} ref={heading}>History</h1><p className="page-sub">Review stored results and keep track of analyst notes.</p></div><Button variant="primary" icon={<Icon name="plus" size={16} />} onClick={newAnalysis}>New analysis</Button></div>
    <p className="reminder"><Icon name="info" size={16} /><span><strong>Decision support only:</strong> results do not prove fraud or verify identity.</span></p>
    <Filters key={location.search} query={query} counts={ready?.counts} />
    {body === null && <div className="panel" aria-busy="true"><p className="sr" role="status">Loading history…</p><div className="history-skel">{[72, 88, 64, 80, 70, 90, 76, 84].map((width, i) => <div key={i} className="skel" style={{ width: `${width}%` }} />)}</div></div>}
    {body === 'failed' && <div className="panel state"><div className="state-text" role="alert"><h2>History could not be loaded</h2><p className="muted small">The service did not return the stored results. No results were changed.</p></div><Button variant="primary" onClick={retry}>Retry</Button></div>}
    {ready && <><p className="count-line"><strong className="num">{resultCount(ready.total)}</strong><span className="muted">{filtered ? 'matching filters' : 'all stored results'}</span></p>
      {ready.items.length > 0 ? <Rows body={ready} query={query} returnTo={`/history${location.search}`} /> : <div className="panel state"><h2>{ready.total > 0 ? 'No results on this page' : filtered ? 'No matching results' : 'No analyses yet'}</h2><p className="small muted">{filtered || ready.total > 0 ? 'Try another filter or return to the first page.' : 'Results appear here after the first analysis. Only results are stored: no audio and no original filenames.'}</p><Link className="btn btn-quiet" to={href({ ...query, page: undefined })}>First page</Link></div>}</>}
    <p className="small muted">Only results, request IDs and analyst notes are stored. No audio, no original filenames, no per-analyst figures.</p>
  </>
}
