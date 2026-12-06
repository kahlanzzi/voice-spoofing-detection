// S9 "Analysis activity" (Stage 18 Phase 2, step 4): the D67 Enterprise card (preview line 29; CSS .chart, .bars,
// .chartaxis, .barlabel, .chartfooter, .charttable), drawn by hand in SVG (no chart library in web/: decided with
// Malak on 5 Dec). Data and words come from overview/activity.ts.
//
// Accessibility (HANDOFF §7 "Charts"): a summary sentence describes the card; each day is a full-height focusable
// area (role img) whose label gives the date, total and the three verdict counts, so a zero day can be reached too;
// "Show data table" (aria-expanded, aria-controls) adds the same numbers as a table under the chart, as the preview
// does. The bars use --accent and today --accent-active plus the word "Today" on the axis: the preview's light bar
// colour (indigo 200) is about 1.5:1 on white, under the 3:1 of WCAG 1.4.11, and colour is never the only signal (D65).
// The scale is geometry only (activity.ts scaleTop). A dashed line separates the previous period from the current one.
import { useId, useState } from 'react'
import Button from '../components/Button'
import type { Activity } from '../overview/activity'
import { formatCount } from '../overview/figures'

const BAR_WIDTH = 0.56

export default function OverviewActivity({ activity }: { activity: Activity }) {
  const [table, setTable] = useState(false)
  const tableId = useId()
  const summaryId = useId()
  const { days, top, ticks } = activity
  const split = days.findIndex((day) => day.period === 'current')
  return (
    <section className="panel activity" aria-labelledby="activity-h" aria-describedby={summaryId}>
      <div className="card-head">
        <div>
          <h2 id="activity-h">Analysis activity</h2>
          <p className="card-sub num">{activity.range}</p>
        </div>
        <span className="count-badge num">{activity.badge}</span>
      </div>
      <div className="activity-body">
        <p className="activity-summary" id={summaryId}>
          {activity.summary}
        </p>
        <div className="chart">
          <div className="chart-axis num" aria-hidden="true">
            {ticks.map((tick) => (
              <span key={tick}>{formatCount(tick)}</span>
            ))}
          </div>
          <div className="chart-area">
            <svg
              className="chart-plot"
              viewBox={`0 0 ${days.length} 100`}
              preserveAspectRatio="none"
              role="group"
              aria-label={`Analyses per day, ${activity.range}`}
            >
              {[0, 25, 50, 75, 100].map((y) => (
                <line key={y} className="chart-grid" x1={0} x2={days.length} y1={y} y2={y} vectorEffect="non-scaling-stroke" />
              ))}
              {split > 0 && (
                <line className="chart-split" x1={split} x2={split} y1={0} y2={100} vectorEffect="non-scaling-stroke" />
              )}
              {days.map((day, index) => {
                const height = day.total === 0 ? 0 : Math.max(1.5, (day.total / top) * 100)
                return (
                  <g key={day.date}>
                    <rect
                      className={day.today ? 'chart-bar chart-bar-today' : 'chart-bar'}
                      x={index + (1 - BAR_WIDTH) / 2}
                      y={100 - height}
                      width={BAR_WIDTH}
                      height={height}
                      aria-hidden="true"
                    />
                    <rect
                      className="chart-hit"
                      x={index}
                      y={0}
                      width={1}
                      height={100}
                      tabIndex={0}
                      role="img"
                      aria-label={day.label}
                      data-testid={`bar-${day.date}`}
                      vectorEffect="non-scaling-stroke"
                    />
                  </g>
                )
              })}
            </svg>
            <div className="chart-labels" aria-hidden="true">
              {days.map((day) => (
                <span key={day.date} className={day.today ? 'chart-label chart-label-today' : 'chart-label'}>
                  {day.axisLabel}
                </span>
              ))}
            </div>
          </div>
        </div>
        <div className="chart-foot">
          <span className="legend-key">
            <i className="key" aria-hidden="true" />
            Analyses per day, all verdicts
          </span>
          <Button variant="link" aria-expanded={table} aria-controls={tableId} onClick={() => setTable((open) => !open)}>
            {table ? 'Hide data table' : 'Show data table'}
          </Button>
        </div>
        <div className="table-wrap chart-table" id={tableId} hidden={!table} tabIndex={table ? 0 : undefined} role="region" aria-label="Analyses per day, table">
          <table className="data num">
            <caption className="sr">{`Analyses per day by verdict, ${activity.range}`}</caption>
            <thead>
              <tr>
                <th scope="col">Day</th>
                <th scope="col">Period</th>
                <th scope="col">Likely synthetic</th>
                <th scope="col">Cannot decide</th>
                <th scope="col">Likely authentic</th>
                <th scope="col">Total</th>
              </tr>
            </thead>
            <tbody>
              {days.map((day) => (
                <tr key={day.date}>
                  <th scope="row">{day.dayName}</th>
                  <td>{day.period === 'previous' ? 'Previous' : 'Last'}</td>
                  <td>{formatCount(day.synthetic)}</td>
                  <td>{formatCount(day.uncertain)}</td>
                  <td>{formatCount(day.authentic)}</td>
                  <td>{formatCount(day.total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  )
}
