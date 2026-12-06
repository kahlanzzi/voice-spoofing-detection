// D67 Enterprise Result: server verdict/risk, D63 policy and windows, then review actions and metadata.
import type { ReactNode, Ref } from 'react'
import type { DisplayAnalysis, RiskLevel, Verdict } from '../api/types'
import { formatAnalyzedAt, timeZoneLabel } from '../history/analyzedAt'
import AudioWindows from './AudioWindows'
import DecisionBoard from './DecisionBoard'
import Icon, { type IconName } from './Icon'
import { EXPLANATION, isMockResult, REQUIRED_ACTION, RISK_TEXT, VERDICT_TEXT } from './resultText'
import './ResultCard.css'

const LOOK: Record<Verdict, { className: string; icon: IconName }> = {
  synthetic: { className: 'r-syn', icon: 'alert' }, uncertain: { className: 'r-unc', icon: 'help' }, authentic: { className: 'r-auth', icon: 'shieldcheck' },
}
const RISK_ICON: Record<RiskLevel, IconName> = { LOW: 'down', MEDIUM: 'minus', HIGH: 'up' }

interface Props {
  analysis: DisplayAnalysis
  fileName?: string // Compatibility only; never rendered (D67 (4)).
  createdAt?: string
  headingRef?: Ref<HTMLHeadingElement>
  children?: ReactNode
}

export default function ResultCard({ analysis, createdAt, headingRef, children }: Props) {
  const { prediction, risk_level: risk } = analysis
  const look = LOOK[prediction]
  const action = REQUIRED_ACTION[prediction]
  const output = analysis.confidence.toFixed(2)
  const available = analysis.spoof_probability != null && analysis.threshold != null && analysis.uncertain_band != null
  const provenance = analysis.policy_provenance
  return (
    <article className={`result-layout ${look.className}`} aria-labelledby="res-h">
      <div className="result-main">
        <section className="result">
          <div className="result-top">
            <div className="page-head"><p className="kicker">Analysis complete</p>{isMockResult(analysis) && <span className="tag tag-demo">Mock result</span>}</div>
            <h2 id="res-h" tabIndex={-1} ref={headingRef}><Icon name={look.icon} size={26} />{VERDICT_TEXT[prediction]}</h2>
            <p className="explain">{EXPLANATION[prediction]}</p>
            <p className="mono small result-id">{analysis.request_id}</p>
          </div>
          <p className="api-notice"><strong>Notice from the service:</strong> {analysis.notice}</p>
          <div className="result-body">
            <div className="result-metrics">
              <div><p className="small muted">Synthetic score</p><strong className="result-number mono">{available ? analysis.spoof_probability!.toPrecision(6) : 'Exact score not available'}</strong><p className="small muted">{available ? 'Calibrated probability · 0 to 1' : 'This record has no calibrated spoof probability.'}</p></div>
              <div><p className="small muted">Risk level</p><span className="risk"><Icon name={RISK_ICON[risk]} size={14} />{RISK_TEXT[risk].toUpperCase()}</span><p className="small muted">Based on the server’s decision policy</p></div>
            </div>
            {available && <DecisionBoard policy={{ spoof_probability: analysis.spoof_probability!, threshold: analysis.threshold!, uncertain_band: analysis.uncertain_band! }} />}
            {available && provenance && <p className="small muted">The binary threshold is the val-B EER point. The band was fitted for a deferral target of {(provenance.target_deferral * 100).toPrecision(3)}%; observed deferral on the fit set: {(provenance.deferral_on_fit * 100).toPrecision(3)}%. These are validation-policy values, not a guarantee for this recording.</p>}
          </div>
        </section>
        <AudioWindows windows={analysis.windows} />
        <p className="reminder"><Icon name="info" size={16} /><span><strong>Decision support only:</strong> results do not prove fraud or verify identity.</span></p>
      </div>
      <aside className="result-aside">
        <section className="panel panel-pad todo" aria-labelledby="todo-h">
          <h3 id="todo-h"><Icon name={prediction === 'uncertain' ? 'alert' : 'check'} size={18} />{action.heading}</h3>
          <ul>{action.items.map((item) => <li key={item}>{item}</li>)}</ul>
        </section>
        <section className="panel" aria-labelledby="meta-h">
          <div className="panel-pad"><h3 className="section-h" id="meta-h">Recording details</h3>
            <dl className="kv"><dt>Request ID</dt><dd><code className="mono">{analysis.request_id}</code></dd>
              {createdAt && <><dt>Analyzed</dt><dd><time dateTime={createdAt}>{formatAnalyzedAt(createdAt)} {timeZoneLabel(createdAt)}</time></dd></>}
              <dt>Storage</dt><dd>No audio or original filename is stored. The audio is deleted when processing finishes.</dd>
            </dl>
          </div>
          <details className="more"><summary>Technical details</summary><div className="more-body">
            <div className="score-def"><p><strong>Calibrated model output:</strong> <span className="score-val">{output}</span> <span className="muted">(range 0.50 to 1.00)</span></p>
              <p>Confidence is the model’s output for whichever outcome it finds more likely. The frozen risk policy determines the verdict and risk band{prediction === 'uncertain' && ', which is why a “Cannot decide” result can show a high value'}.</p>
              <p>It is <strong>not</strong>:</p><ul><li>the probability that fraud occurred;</li><li>the probability that the verdict is correct;</li><li>{`a percentage of certainty (${output} does not mean “${Math.round(analysis.confidence * 100)}% certain”).`}</li></ul>
            </div>
            <dl className="kv"><dt>Model version</dt><dd className="mono">{analysis.model_version}</dd><dt>Preprocessing profile</dt><dd className="mono">{analysis.profile_version}</dd><dt>Risk policy</dt><dd className="mono">{analysis.policy_version}</dd><dt>API fields</dt><dd className="mono">{`prediction = ${prediction}, confidence = ${output}, risk_level = ${risk}`}</dd>
              {available && <><dt>Unrounded mean p</dt><dd className="mono">{String(analysis.spoof_probability)}</dd><dt>Uncertain band</dt><dd className="mono">{analysis.uncertain_band!.join(' – ')}</dd></>}
              {provenance && <><dt>Fit set counts (spoof / bona fide)</dt><dd className="mono">{provenance.n_spoof_fit} / {provenance.n_bonafide_fit}</dd><dt>Bundle manifest SHA-256</dt><dd className="mono">{provenance.bundle_manifest_sha256}</dd></>}
            </dl>
          </div></details>
        </section>
        {children}
      </aside>
    </article>
  )
}
