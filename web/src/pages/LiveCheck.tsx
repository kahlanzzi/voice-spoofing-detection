// L2 Live Check: browser capture only forwards mono PCM; all speech filtering, scores and decisions come from L1.
import { useState } from 'react'
import type { Verdict } from '../api/types'
import Button from '../components/Button'
import Icon, { type IconName } from '../components/Icon'
import { VERDICT_SHORT } from '../components/resultText'
import { useLiveSession, type LivePhase } from '../live/useLiveSession'
import './LiveCheck.css'

const VERDICT_ICON: Record<Verdict, IconName> = { synthetic: 'alert', uncertain: 'help', authentic: 'shieldcheck' }

function windowLabel(label: Verdict | 'no_speech') {
  return label === 'no_speech'
    ? <><Icon name="minus" size={13} /><span>No speech</span></>
    : <><Icon name={VERDICT_ICON[label]} size={13} /><span>{VERDICT_SHORT[label]}</span></>
}

function phaseLabel(phase: LivePhase): string {
  if (phase === 'listening') return 'Listening'
  if (phase === 'connecting') return 'Connecting'
  if (phase === 'requesting') return 'Starting'
  if (phase === 'stopping') return 'Finalizing'
  if (phase === 'complete') return 'Complete'
  if (phase === 'error') return 'Unavailable'
  return 'Ready'
}

export default function LiveCheck() {
  const [consent, setConsent] = useState(false)
  const { view, start, stop, reset } = useLiveSession()
  const busy = view.phase === 'requesting' || view.phase === 'connecting' || view.phase === 'stopping'
  const active = busy || view.phase === 'listening'
  const keptWindows = view.windows.filter((window) => window.p !== null).length
  const running = view.runningResult
  const warmup = view.ready?.warmup_kept_windows
  const statusLabel = phaseLabel(view.phase)

  return (
    <>
      <div className="page-head">
        <div>
          <h1 tabIndex={-1}>Live check</h1>
          <p className="page-sub">Review live audio windows during a call.</p>
        </div>
      </div>

      <div className="live-layout">
        <section className="panel live-controls" aria-labelledby="live-control-title">
          <div className={`live-orb${view.phase === 'listening' ? ' listening' : ''}`} aria-hidden="true">
            <Icon name="wave" size={34} />
          </div>
          <div className="live-phase" data-phase={view.phase}>
            <span className="live-phase-dot" aria-hidden="true" />
            <span>{statusLabel}</span>
          </div>
          <h2 id="live-control-title">Microphone check</h2>
          <p className="small muted live-intro">The microphone is accessed only after you give consent and select Start.</p>
          <label className="live-consent">
            <input type="checkbox" checked={consent} disabled={active} onChange={(event) => setConsent(event.currentTarget.checked)} />
            <span>I have permission to analyze this call’s audio.</span>
          </label>
          <p className="small muted live-consent-note">The other party’s consent may be legally required.</p>
          <div className="live-actions">
            <Button variant="primary" disabled={!consent || active || view.phase === 'complete'} onClick={() => void start()}>
              Start live check
            </Button>
            {active && <Button variant="destructive" disabled={view.phase === 'stopping'} onClick={stop}>Stop</Button>}
            {view.phase === 'complete' && <Button variant="secondary" onClick={() => { setConsent(false); reset() }}>Start another check</Button>}
          </div>
          <p className="live-status" role={view.phase === 'error' ? 'alert' : 'status'} aria-live="polite">{view.message || 'Give consent before starting a live check.'}</p>
          {view.ready && <p className="live-limits small muted">Server limits: {view.ready.window_s}s windows · {view.ready.warmup_kept_windows} kept windows before a verdict · {view.ready.max_session_s}s maximum session.</p>}
        </section>

        <div className="live-results">
          <section className="panel live-result" aria-labelledby="live-result-title">
            <div className="live-card-head">
              <div><p className="kicker">Server result</p><h2 id="live-result-title">Running verdict</h2></div>
              {running && <span className={`verdict-tag verdict-${running.prediction}`}><Icon name={VERDICT_ICON[running.prediction]} size={13} />{VERDICT_SHORT[running.prediction]}</span>}
            </div>
            {running ? (
              <dl className="live-metrics">
                <div><dt>Spoof probability</dt><dd className="mono">{running.spoof_probability.toFixed(3)}</dd></div>
                <div><dt>Risk level</dt><dd>{running.risk_level}</dd></div>
                <div><dt>Confidence</dt><dd className="mono">{running.confidence.toFixed(3)}</dd></div>
              </dl>
            ) : view.phase === 'listening' || view.phase === 'stopping' || view.phase === 'complete' ? (
              <p className="live-empty-result">{view.phase === 'complete' ? 'More speech was needed. No verdict is available.' : 'More speech needed. No verdict is available yet.'}</p>
            ) : (
              <p className="live-empty-result">A server verdict appears after the required speech windows are processed.</p>
            )}
            {warmup !== undefined && (view.phase === 'listening' || view.phase === 'stopping') && keptWindows < warmup && (
              <p className="live-warmup">{keptWindows} of {warmup} kept windows received.</p>
            )}
            {view.trend !== null && <p className="live-trend">Recent five-window trend · <span className="mono">{view.trend.toFixed(3)}</span></p>}
          </section>

          <section className="panel live-timeline" aria-labelledby="live-timeline-title">
            <div className="live-card-head"><div><p className="kicker">Processed in order</p><h2 id="live-timeline-title">Audio windows</h2></div><span className="tag">{view.windows.length}</span></div>
            {view.windows.length === 0 ? (
              <p className="live-empty-result">Completed audio windows will appear here. No recording is stored by the browser.</p>
            ) : (
              <ol className="live-window-list" aria-live="polite" aria-relevant="additions" aria-atomic="false">
                {view.windows.map((window) => (
                  <li key={window.index}>
                    <span className="live-window-index">{window.index + 1}</span>
                    <span className="live-window-time">{window.start_s}–{window.end_s}s</span>
                    <span className={`live-window-label verdict-${window.label}`}>{windowLabel(window.label)}</span>
                    <span className="live-window-score mono">{window.p === null ? '—' : window.p.toFixed(3)}</span>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      </div>

      <p className="live-notice"><Icon name="info" size={16} /> Decision support only. This check does not verify identity or prove fraud. Audio is streamed for server-side in-memory processing; the browser does not save a recording.</p>
    </>
  )
}
