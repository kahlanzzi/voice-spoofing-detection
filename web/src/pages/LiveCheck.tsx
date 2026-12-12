// L2 Live Check page (Stage 18; D67 Enterprise). The capture and server protocol are kept in the live module.
import './LiveCheck.css'

export default function LiveCheck() {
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
          <div className="live-orb" aria-hidden="true"><span /></div>
          <h2 id="live-control-title">Microphone check</h2>
          <p className="small muted">Consent is required before microphone access begins.</p>
        </section>
        <div className="live-results">
          <section className="panel live-result" aria-labelledby="live-result-title">
            <h2 id="live-result-title">Running verdict</h2>
            <p className="small muted">A verdict appears after the server has enough speech windows.</p>
          </section>
          <section className="panel live-timeline" aria-labelledby="live-timeline-title">
            <h2 id="live-timeline-title">Audio windows</h2>
            <p className="small muted">Completed windows will appear here in order.</p>
          </section>
        </div>
      </div>
      <p className="live-notice">Decision support only. This check does not verify identity or prove fraud. The other party’s consent may be legally required.</p>
    </>
  )
}
