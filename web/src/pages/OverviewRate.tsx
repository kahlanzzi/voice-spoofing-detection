// S9 bottom row (Stage 18 Phase 2, step 5): "Cannot decide" rate and Verdict distribution, the D67 `.rowbottom`
// cards (preview line 29; CSS .ratebody, .donut, .rateinfo, .splitrow, .track). Data and words: overview/rate.ts.
//
// The ring is SVG (a circle of circumference 100, so the dash length is the share in per cent); the period bars and
// the reference line are the preview's HTML tracks. Every value on them is also written as text next to them, so the
// graphics are aria-hidden; "Show data table" gives the same values as a table (HANDOFF §7 "Charts"). The reference
// line is dashed and named in text: colour is never the only signal (D65). The explanation under the card is the
// analyst prototype's monitoring-marker text (line 1162), with the name agreed on 5 Dec.
import { useId, useState } from 'react'
import Button from '../components/Button'
import type { DistributionRow, Rate } from '../overview/rate'
import { formatCount } from '../overview/figures'

function percent(value: number, top: number): string {
  return `${Math.min(100, (value / top) * 100)}%`
}

export function OverviewRate({ rate, period }: { rate: Rate; period: string }) {
  const [table, setTable] = useState(false)
  const tableId = useId()
  const summaryId = useId()
  return (
    <section className="panel rate" aria-labelledby="rate-h" aria-describedby={summaryId}>
      <div className="card-head">
        <div>
          <h2 id="rate-h">“Cannot decide” rate</h2>
          <p className="card-sub">{`Share of analyses with a Cannot decide result, ${period.toLowerCase()} and the period before.`}</p>
        </div>
        <Button variant="link" aria-expanded={table} aria-controls={tableId} onClick={() => setTable((open) => !open)}>
          {table ? 'Hide data table' : 'Show data table'}
        </Button>
      </div>
      <div className="rate-body">
        <div className="ring" aria-hidden="true">
          <svg viewBox="0 0 36 36">
            <circle className="ring-track" cx="18" cy="18" r="15.9155" />
            {rate.ring !== null && (
              <circle className="ring-value" cx="18" cy="18" r="15.9155" strokeDasharray={`${rate.ring * 100} 100`} transform="rotate(-90 18 18)" />
            )}
          </svg>
          <div className="ring-text">
            <b className="num">{rate.ringText}</b>
            <small>cannot decide</small>
          </div>
        </div>
        <div className="rate-info">
          <ul className="rate-bars">
            {rate.bars.map((item) => (
              <li key={item.period} className={`rate-row rate-${item.period}`}>
                <span className="rate-name">{item.name}</span>
                <span className="track" aria-hidden="true">
                  {item.share !== null && <i style={{ width: percent(item.share, rate.top) }} />}
                  <span className="rate-ref" style={{ left: percent(rate.reference, rate.top) }} />
                </span>
                <span className="rate-value num">
                  {item.value}
                  <span className="rate-detail">{item.share === null ? '' : ` · ${item.detail}`}</span>
                </span>
              </li>
            ))}
          </ul>
          <p className="rate-legend">
            <span className="ref-key" aria-hidden="true" />
            {`Deferral rate on validation data: ${rate.referenceText} (${rate.policy})`}
          </p>
          <p className="rate-summary" id={summaryId}>
            {rate.summary}
          </p>
        </div>
      </div>
      <div className="table-wrap chart-table rate-table" id={tableId} hidden={!table} tabIndex={table ? 0 : undefined} role="region" aria-label="Cannot decide rate, table">
        <table className="data num">
          <caption className="sr">Cannot decide share by period, with the deferral rate on validation data</caption>
          <thead>
            <tr>
              <th scope="col">Period</th>
              <th scope="col">Cannot decide</th>
              <th scope="col">Share</th>
            </tr>
          </thead>
          <tbody>
            {rate.bars.map((item) => (
              <tr key={item.period}>
                <th scope="row">{item.name}</th>
                <td>{item.share === null ? '—' : item.detail}</td>
                <td>{item.value}</td>
              </tr>
            ))}
            <tr>
              <th scope="row">{`Deferral rate on validation data (${rate.policy})`}</th>
              <td>—</td>
              <td>{rate.referenceText}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="rate-note">
        The deferral rate on validation data is the share of Cannot decide results the frozen policy produced on validation data. It is not a live
        accuracy measurement or a performance target. A period above it is not, by itself, evidence that the model has degraded.{' '}
        <span className="muted">{`(deferral_on_fit = ${rate.reference.toFixed(4)}, ${rate.policy}, from the loaded model.)`}</span>
      </p>
    </section>
  )
}

export function OverviewDistribution({ rows, period, total }: { rows: readonly DistributionRow[]; period: string; total: number }) {
  return (
    <section className="panel distribution" aria-labelledby="dist-h">
      <div className="card-head">
        <div>
          <h2 id="dist-h">Verdict distribution</h2>
          <p className="card-sub num">{`${period} · ${formatCount(total)} ${total === 1 ? 'analysis' : 'analyses'}`}</p>
        </div>
      </div>
      <ul className="split">
        {rows.map((row) => (
          <li key={row.verdict} className={`split-row split-${row.verdict}`}>
            <span className="split-name">{row.label}</span>
            <span className="track" aria-hidden="true">
              <i style={{ width: `${row.fraction * 100}%` }} />
            </span>
            <span className="split-value num">{row.value}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
