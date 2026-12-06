// S9 Overview (HANDOFF §1 line 31, §6 line 165; HANDOFF-v3 §4; layout: the D67 Enterprise preview
// docs/design/voicecheck-enterprise-d67.html line 29), Stage 18 Phase 2: step 1 the data, the two periods and the page
// states; step 2 the page head and stat cards, the line of figures under the heading (today, median, as of) and the
// mock banner; step 3 the Needs review card; step 4 the activity chart beside it;
// step 5 the Cannot decide rate against the deferral line, the verdict distribution and the time-zone note.
//
// One load per entry, as History: two GET /api/stats calls (overview/stats.ts), no timer, no polling; Retry loads again.
// The state is the page's, so each entry starts on the skeleton and an answer that lands after leaving is ignored. A
// null answer is a dropped one (the guard is already moving to S1).
//
// States: loading (skeleton + status line); statistics unavailable (A failed: one alert + Retry); no analyses in the
// period (A total 0: the head, periods and figures line, and the empty panel; no stat cards); loaded. A null figure is
// "Not available" for that figure only (overview/figures.ts). B failed → "Previous period not available." in place of the comparison period; the
// current period is shown as usual. Both periods are labelled with their dates and the API's time zone.
//
// Mock: monitoring_marker.mock says the mock analyzer is loaded, and a store holds one kind only (§4.7), so every figure
// on the page counts mock results; the banner says so on the loaded and empty states. It is part of the page, so it has
// no role (Banner.tsx). "As of" is generated_at in the browser's zone with its offset, as S10 (status/checkedAt.ts).
//
// State wording from the analyst prototype (lines 1116, 1119; the D67 preview has no loading, empty or error state),
// except the failure sentence: the prototype's "Analyze and History still work" is a claim this page cannot check, so
// it says what History says instead. Focus moves only on Retry, which
// unmounts the button that holds it (HANDOFF §7). The shell owns main; PageChange moves focus to the h1.
import { useEffect, useRef, useState } from 'react'
import type { StatsResponse } from '../api/types'
import Banner from '../components/Banner'
import Button from '../components/Button'
import Icon from '../components/Icon'
import { buildActivity } from '../overview/activity'
import { metaFigures, periodName, statCards } from '../overview/figures'
import { buildDistribution, buildRate } from '../overview/rate'
import { formatPeriod } from '../overview/period'
import { loadOverview, type OverviewAnswer } from '../overview/stats'
import { useNewAnalysis } from '../shell/useNewAnalysis'
import OverviewActivity from './OverviewActivity'
import OverviewNeedsReview from './OverviewNeedsReview'
import { OverviewDistribution, OverviewRate } from './OverviewRate'
import OverviewStats from './OverviewStats'
// The shared states (.reminder, .skel, .state, .num) are still in History.css; moving them to page.css would touch
// History while Phase 1 rebuilds it, so S9 imports them from there for now.
import './History.css'
import './Overview.css'

type OverviewState = { readonly status: 'loading' } | OverviewAnswer

const LOADING: OverviewState = Object.freeze({ status: 'loading' })

const SKELETON_WIDTHS = [60, 40, 85, 70]

// Two rows under the heading. Periods: "Last 7 days: 29 Nov – 5 Dec 2026 · days counted in UTC" and "Previous 7 days:
// 22 Nov – 28 Nov 2026" (or, when B failed, the agreed sentence in place of that line). Figures: today, the median and
// the time the figures were computed. Then the open time-zone decision (api_design §4.7 open decision 6; HANDOFF §10
// "time-zone choice marked as undecided"), in the dashed style of S10's open-decision note.
function Periods({ current, previous }: { current: StatsResponse; previous: StatsResponse | null }) {
  return (
    <div className="overview-periods">
      <dl>
        <div>
          <dt>{periodName(current, 'Last')}</dt>
          <dd className="num" data-testid="period-current">
            {`${formatPeriod(current)} · days counted in ${current.time_zone}`}
          </dd>
        </div>
        {previous !== null && (
          <div>
            <dt>{periodName(previous, 'Previous')}</dt>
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
      <dl className="overview-figures">
        {metaFigures(current).map((figure) => (
          <div key={figure.key}>
            <dt>{figure.label}</dt>
            <dd className="num" data-testid={`meta-${figure.key}`}>
              {figure.value}
            </dd>
          </div>
        ))}
      </dl>
      <p className="overview-decision">
        <Icon name="decision" size={16} />
        <span>
          <strong>Open product decision:</strong>{` the time zone for counting days is not decided yet; days are counted in ${current.time_zone} for now.`}
        </span>
      </p>
    </div>
  )
}

export default function Overview() {
  const [state, setState] = useState<OverviewState>(LOADING)
  const [attempt, setAttempt] = useState(0)
  const heading = useRef<HTMLHeadingElement>(null)
  const newAnalysis = useNewAnalysis()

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
          <p className="page-sub">Recent analyses and results that need attention. The service computes every figure.</p>
        </div>
        <Button variant="primary" icon={<Icon name="plus" size={16} />} onClick={newAnalysis}>
          Analyze a recording
        </Button>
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
      {state.status === 'ready' && state.current.monitoring_marker.mock && (
        <Banner tone="info" icon="info">
          <strong>Mock data:</strong> the service is running the mock analyzer, so every figure here counts mock results.
        </Banner>
      )}
      {state.status === 'ready' && <Periods current={state.current} previous={state.previous} />}
      {state.status === 'ready' && state.current.total > 0 && (
        <>
          <OverviewStats cards={statCards(state.current, state.previous)} />
          <div className="dash-grid">
            <OverviewActivity activity={buildActivity(state.current, state.previous)} />
            <OverviewNeedsReview stats={state.current} />
          </div>
          <div className="row-bottom">
            <OverviewRate rate={buildRate(state.current, state.previous)} period={periodName(state.current, 'Last')} />
            <OverviewDistribution rows={buildDistribution(state.current)} period={periodName(state.current, 'Last')} total={state.current.total} />
          </div>
        </>
      )}
      {state.status === 'ready' && state.current.total === 0 && (
        <div className="panel state">
          <div className="state-icon">
            <Icon name="grid" size={22} />
          </div>
          <div className="state-text">
            <h2>{`No analyses in the ${periodName(state.current, 'Last').toLowerCase()}`}</h2>
            <p className="muted small">Figures and charts appear once recordings have been analyzed in this period.</p>
          </div>
        </div>
      )}
      <p className="small muted">Operational figures only: no accuracy measurement, no per-analyst figures.</p>
    </>
  )
}
