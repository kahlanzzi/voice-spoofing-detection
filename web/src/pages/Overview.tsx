// S9 Overview (HANDOFF §1 line 31, §6 line 165; HANDOFF-v3 §4; prototype lines 1111-1119), Stage 18 Phase 2 step 1:
// the data, the two periods and the page states. The cards, the Needs review list, the charts and the deferral line come
// in steps 2 to 5 (handoff v24 build order); until then the loaded state shows only the two period lines.
//
// One load per entry, as History: two GET /api/stats calls (overview/stats.ts), no timer, no polling; Retry loads again.
// The state is the page's, so each entry starts on the skeleton and an answer that lands after leaving is ignored. A
// null answer is a dropped one (the guard is already moving to S1).
//
// States: loading (skeleton + status line); statistics unavailable (A failed: one alert + Retry); no analyses in the
// period (A total 0); loaded. B failed → "Previous period not available." in place of the comparison period; the
// current period is shown as usual. Both periods are labelled with their dates and the API's time zone.
//
// Words from the prototype (lines 1116, 1119) except the failure sentence: the prototype's "Analyze and History still
// work" is a claim this page cannot check, so it says what History says instead. Focus moves only on Retry, which
// unmounts the button that holds it (HANDOFF §7). The shell owns main; PageChange moves focus to the h1.
import { useEffect, useRef, useState } from 'react'
import type { StatsResponse } from '../api/types'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { dayCount, formatPeriod } from '../overview/period'
import { loadOverview, type OverviewAnswer } from '../overview/stats'
// The shared states (.reminder, .skel, .state, .num) are still in History.css; moving them to page.css would touch
// History while Phase 1 rebuilds it, so S9 imports them from there for now.
import './History.css'
import './Overview.css'

type OverviewState = { readonly status: 'loading' } | OverviewAnswer

const LOADING: OverviewState = Object.freeze({ status: 'loading' })

const SKELETON_WIDTHS = [60, 40, 85, 70]

function daysLabel(stats: StatsResponse): string {
  const days = dayCount(stats.from, stats.to)!
  return `${days} ${days === 1 ? 'day' : 'days'}`
}

// "Last 7 days: 29 Nov – 5 Dec 2026 · days counted in UTC" and "Previous 7 days: 22 Nov – 28 Nov 2026", or, when B
// failed, the agreed sentence in place of the second line.
function Periods({ current, previous }: { current: StatsResponse; previous: StatsResponse | null }) {
  return (
    <div className="overview-periods">
      <dl>
        <div>
          <dt>{`Last ${daysLabel(current)}`}</dt>
          <dd className="num" data-testid="period-current">
            {`${formatPeriod(current)} · days counted in ${current.time_zone}`}
          </dd>
        </div>
        {previous !== null && (
          <div>
            <dt>{`Previous ${daysLabel(previous)}`}</dt>
            <dd className="num" data-testid="period-previous">
              {formatPeriod(previous)}
            </dd>
          </div>
        )}
      </dl>
      {previous === null && (
        <p className="muted" data-testid="period-previous">
          Previous period not available.
        </p>
      )}
    </div>
  )
}

export default function Overview() {
  const [state, setState] = useState<OverviewState>(LOADING)
  const [attempt, setAttempt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    let here = true
    void loadOverview().then((answer) => {
      if (here && answer !== null) setState(answer)
    })
    return () => {
      here = false
    }
  }, [attempt])

  function retry() {
    heading.current?.focus()
    setState(LOADING)
    setAttempt((count) => count + 1)
  }

  return (
    <>
      <div className="sr" aria-live="polite" aria-atomic="true" id="overview-announcer">
        {state.status === 'ready' && (state.previous === null ? 'Overview loaded. Previous period not available.' : 'Overview loaded.')}
      </div>
      <div className="page-head">
        <div>
          <h1 tabIndex={-1} ref={heading}>
            Overview
          </h1>
          <p className="page-sub">Operational activity from stored results. The service computes every figure.</p>
        </div>
      </div>
      <p className="reminder">
        <Icon name="info" size={16} />
        <span>
          <strong>Decision support only:</strong> results do not prove fraud or verify identity.
        </span>
      </p>
      {state.status === 'loading' && (
        <div className="panel overview-loading" aria-busy="true">
          <p className="sr" role="status">
            Loading statistics…
          </p>
          <div className="overview-skel">
            {SKELETON_WIDTHS.map((width) => (
              <div key={width} className="skel" style={{ width: `${width}%` }} />
            ))}
          </div>
        </div>
      )}
      {state.status === 'failed' && (
        <div className="panel state">
          <div className="state-icon err">
            <Icon name="alert" size={22} />
          </div>
          <div className="state-text" role="alert">
            <h2>Statistics are unavailable</h2>
            <p className="muted small">The service did not return the statistics. No results were changed.</p>
          </div>
          <Button variant="primary" icon={<Icon name="refresh" size={16} />} onClick={retry}>
            Retry
          </Button>
        </div>
      )}
      {state.status === 'ready' && <Periods current={state.current} previous={state.previous} />}
      {state.status === 'ready' && state.current.total === 0 && (
        <div className="panel state">
          <div className="state-icon">
            <Icon name="grid" size={22} />
          </div>
          <div className="state-text">
            <h2>{`No analyses in the last ${daysLabel(state.current)}`}</h2>
            <p className="muted small">Figures and charts appear once recordings have been analyzed in this period.</p>
          </div>
        </div>
      )}
      <p className="small muted">Operational figures only: no accuracy measurement, no per-analyst figures.</p>
    </>
  )
}
