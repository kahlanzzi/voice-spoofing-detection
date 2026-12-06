import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router'
import type { StoredAnalysis } from '../api/types'
import Button from '../components/Button'
import ResultCard from '../components/ResultCard'
import { loadStoredResult } from '../history/history'
import NoteEditor from '../notes/NoteEditor'
import './History.css'

export default function AnalysisDetails() {
  const { requestId } = useParams()
  const location = useLocation()
  const [answer, setAnswer] = useState<{ key: string; value: StoredAnalysis | 'failed' | 'missing' } | null>(null)
  const [attempt, setAttempt] = useState(0)
  const key = `${requestId}|${attempt}`
  const value = answer?.key === key ? answer.value : null
  const state: unknown = location.state
  const returnTo = state && typeof state === 'object' && 'returnTo' in state && typeof state.returnTo === 'string'
    && (state.returnTo === '/history' || state.returnTo.startsWith('/history?') || state.returnTo === '/reviews' || state.returnTo.startsWith('/reviews?')) ? state.returnTo : '/history'
  const returnLabel = returnTo.startsWith('/reviews') ? 'Flagged reviews' : 'History'
  useEffect(() => {
    let here = true
    void loadStoredResult(requestId!).then((result) => { if (here && result !== null) setAnswer({ key, value: result }) })
    return () => { here = false }
  }, [requestId, key])
  return <>
    <div className="page-head"><div><h1 tabIndex={-1}>Analysis details</h1><p className="page-sub">Stored result · <code className="history-id">{requestId}</code></p></div><Link className="btn btn-quiet" to={returnTo}>Back to {returnLabel}</Link></div>
    {value === null && <div className="panel panel-pad" aria-busy="true"><p role="status">Loading saved result…</p></div>}
    {value === 'missing' && <div className="panel state"><h2>Result not found</h2><p className="muted">No stored result has this request ID.</p><Link className="btn btn-quiet" to={returnTo}>Return to {returnLabel}</Link></div>}
    {value === 'failed' && <div className="panel state"><p role="alert">The saved result could not be loaded. No result or note was changed.</p><Button variant="primary" onClick={() => setAttempt((n) => n + 1)}>Retry</Button></div>}
    {value !== null && value !== 'failed' && value !== 'missing' && <ResultCard analysis={value.analysis} createdAt={value.created_at}><NoteEditor key={value.analysis.request_id} requestId={value.analysis.request_id} note={value.note} /></ResultCard>}
  </>
}
