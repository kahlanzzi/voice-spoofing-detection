// S9 "Needs review" (Stage 18 Phase 2, step 3): the D67 Enterprise card (preview line 29 `.cardhead` + `.queue`,
// renderOverview override line 117), filled from GET /api/stats `awaiting_note` (§4.7), never from a second call:
//   - the count badge is `awaiting_note.total` (results of the period with a verdict of Likely synthetic or Cannot
//     decide and no note);
//   - the list is `awaiting_note.recent`, the service's 6 newest, in its order (newest first, as History);
//   - each item: request ID (D67 (4): the request ID identifies a result; no filename exists), analysed time in the
//     browser's zone with its offset (as S10), the shipped VerdictPill (verdict + risk, icon + text), and a Review
//     link to the stored result `/history/:requestId` (S8; HANDOFF §2 flow "Overview → open request ID");
//     (the space before the hidden part sits outside the span: a leading space inside it is dropped from the
//     accessible name, which would read "Reviewresult");
//   - "View all in History" opens exactly this set on S7: `verdict=synthetic&verdict=uncertain&note=missing` and the
//     period's `from`/`to` (api_design §4.4 "Pending"; History reads the days as UTC days while stats_time_zone is
//     UTC, the same days as §4.7), built with History's own historySearch so both pages read one format (PR 225).
// The preview's "All flagged recordings have been reviewed." claims a review; the empty text says only what the
// figure means (prototype line 1167). "Not a count of unresolved cases" keeps HANDOFF v4's definition.
import { Link } from 'react-router'
import type { StatsResponse } from '../api/types'
import Icon from '../components/Icon'
import VerdictPill from '../components/VerdictPill'
import { formatCount, periodName } from '../overview/figures'
import { historySearch } from '../history/history'
import { formatCheckedAt } from '../status/checkedAt'

export const NONE_AWAITING = 'Every Likely synthetic or Cannot decide result in the period has a note.'

export default function OverviewNeedsReview({ stats }: { stats: StatsResponse }) {
  const { total, recent } = stats.awaiting_note
  const period = periodName(stats, 'Last').toLowerCase()
  const all = `/history?${historySearch({ verdict: ['synthetic', 'uncertain'], note: 'missing', from: stats.from, to: stats.to })}`
  return (
    <section className="panel needs" aria-labelledby="needs-h">
      <div className="card-head">
        <div>
          <h2 id="needs-h">Needs review</h2>
          <p className="card-sub">{`Likely synthetic or Cannot decide results from the ${period} with no analyst note. Not a count of unresolved cases.`}</p>
        </div>
        <span className="count-badge num" data-testid="needs-count">
          <span className="sr">Results awaiting a note: </span>
          {formatCount(total)}
        </span>
      </div>
      {recent.length === 0 ? (
        <p className="needs-empty muted small">{NONE_AWAITING}</p>
      ) : (
        <ul className="queue" aria-label="Most recent results awaiting a note, newest first">
          {recent.map(({ analysis, created_at: createdAt }) => (
            <li key={analysis.request_id} className="queue-item">
              <span className="file-icon" aria-hidden="true">
                <Icon name="file" size={16} />
              </span>
              <div className="queue-body">
                <code className="mono queue-id">{analysis.request_id}</code>
                <p className="queue-meta num">{formatCheckedAt(createdAt)}</p>
                <VerdictPill prediction={analysis.prediction} risk={analysis.risk_level} />
              </div>
              <Link className="btn-link" to={`/history/${analysis.request_id}`}>
                Review <span className="sr">{`result ${analysis.request_id}`}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      <div className="card-foot">
        {total > recent.length && <p className="muted small num">{`Showing the ${recent.length} most recent of ${formatCount(total)}.`}</p>}
        <Link className="btn-link" to={all}>
          View all in History
        </Link>
      </div>
    </section>
  )
}
