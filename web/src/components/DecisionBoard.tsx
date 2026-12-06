import type { AnalysisSummary } from '../api/types'
import { boardPosition } from './decisionScale'

export default function DecisionBoard({ policy }: { policy: Pick<AnalysisSummary, 'spoof_probability' | 'threshold' | 'uncertain_band'> }) {
  const { spoof_probability: p, threshold, uncertain_band: band } = policy
  if (p === null || threshold === null || band === null) return null
  const [lower, upper] = band
  return (
    <section className="decision-board" aria-labelledby="board-h">
      <h3 id="board-h" className="section-h">Decision board</h3>
      <div className="board-zones" role="img" aria-label={`Synthetic score ${p}. Nonlinear scale from 0 to 1. Lower band bound ${lower}, binary decision threshold ${threshold}, upper band bound ${upper}. The API supplies the final verdict.`}>
        <span className="board-auth" /><span className="board-unc" /><span className="board-syn" />
        <span className="board-threshold" />
        <span className="board-marker" style={{ left: `${boardPosition(p, lower, threshold, upper)}%` }} />
      </div>
      <div className="board-labels mono" aria-hidden="true">
        <span>{lower.toFixed(3)}<small>Lower bound</small></span>
        <span>{threshold.toFixed(3)}<small>Threshold</small></span>
        <span>{upper.toFixed(3)}<small>Upper bound</small></span>
      </div>
      <p className="small muted">Nonlinear scale · model output from 0 to 1. Threshold and uncertain band come from this result’s frozen policy.</p>
    </section>
  )
}
