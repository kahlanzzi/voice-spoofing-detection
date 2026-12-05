import { useEffect, useRef, useState } from 'react'
import { useBeforeUnload, useBlocker } from 'react-router'
import { apiFetch } from '../api/client'
import { isHttpError } from '../api/errors'
import type { Note, RequestId } from '../api/types'
import Button from '../components/Button'
import { formatAnalyzedAt, timeZoneLabel } from '../history/analyzedAt'
import { parseNote } from '../history/history'
import { getSnapshot as getSession } from '../session/session'
import { confirmLeaveNotes, hasUnsavedNotes, setNoteDirty } from './unsaved'
import './notes.css'

export default function NoteEditor({ requestId, note = null }: { requestId: RequestId; note?: Note | null }) {
  const [draft, setDraft] = useState(note?.text ?? '')
  const [saved, setSaved] = useState(note)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [failed, setFailed] = useState(false)
  const owner = useRef(Symbol('note editor'))
  const inFlight = useRef(false)
  const mounted = useRef(false)
  const dirty = draft.trim() !== (saved?.text ?? '')
  useEffect(() => { mounted.current = true; return () => { mounted.current = false } }, [])
  useEffect(() => { const id = owner.current; setNoteDirty(id, dirty); return () => setNoteDirty(id, false) }, [dirty])
  useBeforeUnload((event) => { if (dirty) { event.preventDefault(); event.returnValue = '' } })
  const blocker = useBlocker(() => dirty && hasUnsavedNotes() && getSession().status === 'signedIn')
  useEffect(() => {
    if (blocker.state !== 'blocked') return
    if (confirmLeaveNotes()) blocker.proceed()
    else blocker.reset()
  }, [blocker])

  async function save() {
    if (inFlight.current || !dirty) return
    inFlight.current = true; setBusy(true); setFailed(false); setMessage('')
    try {
      const response = await apiFetch<{ note: unknown }>(`/api/analyses/${requestId}/note`, {
        method: 'PUT', json: { text: draft },
      })
      const updated = parseNote(response.note)
      if (updated === undefined) throw new Error('Invalid note response')
      if (mounted.current) { setSaved(updated); setDraft(updated?.text ?? ''); setNoteDirty(owner.current, false); setMessage(updated ? 'Note saved.' : 'Note removed.') }
    } catch (error) {
      if (mounted.current && !(isHttpError(error) && error.status === 401)) {
        setFailed(true); setMessage('The note could not be saved. Your draft is still here. Check its length and retry.')
      }
    } finally { inFlight.current = false; if (mounted.current) setBusy(false) }
  }
  return <section className="panel panel-pad analyst-note" aria-labelledby="note-h">
    <h3 id="note-h">Analyst note</h3>
    <p className="small muted">Record your verification and action. Do not include passwords or sensitive personal information.</p>
    <label className="field" htmlFor="analyst-note">Review note<textarea id="analyst-note" className="input" rows={5} value={draft} disabled={busy} onChange={(e) => { setDraft(e.target.value); setMessage('') }} /></label>
    <p className="small muted">Leave the text empty and save to remove the existing note.</p>
    {saved && <p className="small muted">Last saved by {saved.updated_by ?? 'an earlier analyst'} · <time dateTime={saved.updated_at}>{formatAnalyzedAt(saved.updated_at)} {timeZoneLabel(saved.updated_at)}</time></p>}
    <div className="actions"><Button variant="primary" busy={busy} disabled={!dirty} onClick={() => void save()}>Save note</Button>{dirty && <Button variant="quiet" disabled={busy} onClick={() => { setDraft(saved?.text ?? ''); setMessage('') }}>Discard changes</Button>}</div>
    {message && <p className={failed ? 'small input-error' : 'small'} role={failed ? 'alert' : 'status'}>{message}</p>}
  </section>
}
