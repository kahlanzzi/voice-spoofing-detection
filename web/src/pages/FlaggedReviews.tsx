import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import type { HistoryQuery, HistoryResponse } from '../api/types'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { isMockResult } from '../components/resultText'
import VerdictPill from '../components/VerdictPill'
import { formatAnalyzedAt, timeZoneLabel } from '../history/analyzedAt'
import { loadHistoryPage } from '../history/history'
import { FLAGGED_VERDICTS, readReviewLocation, reviewHref, type ReviewFilters, type ReviewStatus } from '../reviews/query'
import './FlaggedReviews.css'

function ReviewFilterForm({ status, filters, locationKey, onApply }: { status: ReviewStatus; filters: ReviewFilters; locationKey: string; onApply: (filters: ReviewFilters) => void }) {
  // Keep the form mounted when its URL changes, so Apply and Clear retain keyboard focus.
  // Derive fresh fields from the URL after navigation, including Back and Forward.
  const [draftState, setDraftState] = useState({ key: locationKey, filters })
  const draft = draftState.key === locationKey ? draftState.filters : filters
  const setDraft = (next: ReviewFilters) => setDraftState({ key: locationKey, filters: next })
  const [errorState, setErrorState] = useState({ key: locationKey, message: '' })
  const filterError = errorState.key === locationKey ? errorState.message : ''
  const setFilterError = (message: string) => setErrorState({ key: locationKey, message })

  function applyFilters(event: FormEvent) {
    event.preventDefault()
    if (draft.from && draft.to && draft.from > draft.to) { setFilterError('From must be on or before To.'); return }
    setFilterError('')
    onApply({ ...draft, q: draft.q?.trim() || undefined, page: undefined })
  }

  return <form className="panel panel-pad review-filters" aria-label="Review filters" onSubmit={applyFilters}>
    <label className="field">Search request ID<input className="input mono" value={draft.q ?? ''} onChange={(event) => setDraft({ ...draft, q: event.target.value })} placeholder="Part of a request ID" /></label>
    <label className="field">From (UTC)<input className="input" type="date" value={draft.from ?? ''} onChange={(event) => setDraft({ ...draft, from: event.target.value || undefined })} /></label>
    <label className="field">To (UTC)<input className="input" type="date" value={draft.to ?? ''} onChange={(event) => setDraft({ ...draft, to: event.target.value || undefined })} /></label>
    <div className="actions"><Button variant="primary" type="submit">Apply filters</Button><Link className="btn btn-quiet" to={reviewHref(status)}>Clear filters</Link></div>
    {filterError && <p role="alert" className="input-error small">{filterError}</p>}
  </form>
}

export default function FlaggedReviews() {
  const location = useLocation()
  const navigate = useNavigate()
  const { status, filters } = useMemo(() => readReviewLocation(location.search), [location.search])
  const [answer, setAnswer] = useState<{ key: string; body: HistoryResponse | 'failed' } | null>(null)
  const [attempt, setAttempt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)
  const key = `${location.search}|${attempt}`
  const body = answer?.key === key ? answer.body : null
  const query = useMemo<HistoryQuery>(() => ({
    ...filters,
    verdict: FLAGGED_VERDICTS,
    note: status === 'pending' ? 'missing' : 'present',
  }), [filters, status])
  const returnTo = `${location.pathname}${location.search}`

  useEffect(() => {
    let active = true
    void loadHistoryPage(query).then((result) => { if (active && result !== null) setAnswer({ key, body: result }) })
    return () => { active = false }
  }, [key, query])

  const ready = body && body !== 'failed' ? body : null
  return <>
    <div className="sr" aria-live="polite" aria-atomic="true">{ready && `${status === 'pending' ? 'Pending' : 'Reviewed'} reviews loaded. ${ready.total} results.`}</div>
    <div className="page-head"><div><h1 tabIndex={-1} ref={heading}>Flagged reviews</h1><p className="page-sub">Examine synthetic and uncertain results before taking action.</p></div></div>
    <p className="reminder"><Icon name="info" size={16} /><span><strong>Decision support only:</strong> results do not prove fraud or verify identity.</span></p>
    <nav className="review-tabs" aria-label="Review status">
      <Link to={reviewHref('pending', { ...filters, page: undefined })} aria-current={status === 'pending' ? 'page' : undefined}>Pending review</Link>
      <Link to={reviewHref('reviewed', { ...filters, page: undefined })} aria-current={status === 'reviewed' ? 'page' : undefined}>Reviewed</Link>
    </nav>
    <ReviewFilterForm locationKey={location.key} status={status} filters={filters} onApply={(next) => { void navigate(reviewHref(status, next)) }} />
    {body === null && <div className="panel state" aria-busy="true"><p role="status">Loading reviews…</p></div>}
    {body === 'failed' && <div className="panel state"><div role="alert"><h2>Reviews could not be loaded</h2><p className="muted small">No results or notes were changed.</p></div><Button variant="primary" onClick={() => { heading.current?.focus(); setAttempt((n) => n + 1) }}>Retry</Button></div>}
    {ready && <>
      <p className="count-line"><strong className="num">{ready.total} {ready.total === 1 ? 'result' : 'results'}</strong><span className="muted">{status === 'pending' ? 'pending review' : 'reviewed'}{filters.q || filters.from || filters.to ? ' · matching filters' : ''}</span></p>
      {ready.items.length ? <div className="review-list">{ready.items.map(({ analysis, created_at: created, note }) => <article className="panel panel-pad review-entry" key={analysis.request_id}>
        <div className="review-entry-main"><VerdictPill prediction={analysis.prediction} risk={analysis.risk_level} />{isMockResult(analysis) && <span className="tag tag-demo">Mock result</span>}<h2 className="mono">{analysis.request_id}</h2><p className="small muted"><time dateTime={created}>{formatAnalyzedAt(created)} {timeZoneLabel(created)}</time></p>{note && <p className="review-note">{note.text}</p>}</div>
        <Link className="btn btn-quiet" to={`/history/${analysis.request_id}`} state={{ returnTo }} aria-label={`${status === 'pending' ? 'Review result' : 'View review'} ${analysis.request_id}`}>{status === 'pending' ? 'Review result' : 'View review'}</Link>
      </article>)}</div> : <div className="panel state"><h2>{ready.total ? 'No results on this page' : status === 'pending' ? 'No pending reviews' : 'No reviewed results'}</h2><p className="small muted">{ready.total ? 'Return to the first page.' : status === 'pending' ? 'There are no synthetic or uncertain results without a note matching these filters.' : 'Saved reviews matching these filters will appear here.'}</p>{ready.total > 0 && <Link className="btn btn-quiet" to={reviewHref(status, { ...filters, page: undefined })}>First page</Link>}</div>}
      <nav className="review-pages panel panel-pad" aria-label="Review pages"><span>Page {ready.page}</span><div className="actions">{ready.page > 1 ? <Link className="btn btn-quiet" to={reviewHref(status, { ...filters, page: ready.page - 1 })}>Previous</Link> : <span className="small muted">Previous</span>}{ready.page * ready.page_size < ready.total ? <Link className="btn btn-quiet" to={reviewHref(status, { ...filters, page: ready.page + 1 })}>Next</Link> : <span className="small muted">Next</span>}</div></nav>
    </>}
    <p className="small muted">Only results, request IDs and analyst notes are stored. No audio or original filenames.</p>
  </>
}
