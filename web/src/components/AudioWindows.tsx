import type { AnalysisWindow } from '../api/types'
import Icon from './Icon'
import { VERDICT_SHORT } from './resultText'

export default function AudioWindows({ windows }: { windows: AnalysisWindow[] | null | undefined }) {
  if (!windows) return null
  return (
    <section className="panel panel-pad audio-windows" aria-labelledby="windows-h">
      <div className="page-head"><div><h2 id="windows-h">Audio windows</h2><p className="small muted">Complete, non-overlapping 2-second windows. Labels are supplied by the service.</p></div><span className="tag">{windows.length} windows</span></div>
      <ol className="window-grid">
        {windows.map((window) => (
          <li key={window.index} className={`window-cell window-${window.label}`}>
            <span className="mono small">{window.start_s}–{window.end_s} s</span>
            <strong><Icon name={window.label === 'no_speech' ? 'minus' : window.label === 'authentic' ? 'shieldcheck' : window.label === 'synthetic' ? 'alert' : 'help'} size={14} />{window.label === 'no_speech' ? 'No speech' : VERDICT_SHORT[window.label]}</strong>
            <span className="mono">{window.p === null ? 'Not scored' : window.p.toPrecision(6)}</span>
          </li>
        ))}
      </ol>
      <p className="small muted">No-speech windows remain visible but are excluded from the file mean. Trailing audio shorter than 2 seconds is omitted.</p>
    </section>
  )
}
