import { act, cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { StrictMode } from 'react'
import { createMemoryRouter } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setSessionExpiredHandler } from '../api/client'
import { routes } from '../routing/router'
import { expire, markSignedIn, markSignedOut } from '../session/session'

// S9 step 1 in the real route tree, on the real session, status and limits stores; only fetch is a stand-in, so "one
// load per entry" is checked where it is made. A zone behind UTC, set before any formatter is built: a UTC midnight is
// the evening before there, so a period label read in local time would be one day early and fail (CI runs in UTC).
vi.hoisted(() => {
  vi.stubEnv('TZ', 'America/Los_Angeles')
})

const STATUS = {
  state: 'ready',
  checked_at: '2026-12-05T09:14:05Z',
  checks: { analysis: 'available', history_and_stats: 'available' },
  versions: { model_version: 'mock', profile_version: 'preprocessing-v1', policy_version: 'risk-v1' },
  bundle_manifest_sha256: null,
  deferral_on_fit: 0.0993,
  mock: true,
}

const LIMITS = { formats: ['wav'], max_size_bytes: 1048576, max_duration_s: 60, audio_deletion: 'Deleted' }

const DATES_A = ['2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05']
const DATES_B = ['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-11-28']
const B_PATH = '/api/stats?from=2026-11-22&to=2026-11-28'

function statsBody(dates: string[], perDay = 2) {
  const total = perDay * dates.length
  return {
    from: dates[0],
    to: dates[dates.length - 1],
    time_zone: 'UTC',
    generated_at: '2026-12-05T09:14:05Z',
    today: { date: '2026-12-05', total: perDay },
    total,
    counts: { synthetic: 0, uncertain: 0, authentic: total },
    uncertain_share: total === 0 ? null : 0,
    median_processing_ms: total === 0 ? null : 840,
    awaiting_note: { total: 0, recent: [] },
    days: dates.map((date) => ({ date, synthetic: 0, uncertain: 0, authentic: perDay, total: perDay })),
    monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'risk-v1', mock: true },
  }
}

const json = (code: number, body: unknown) => new Response(JSON.stringify(body), { status: code })
const apiError = (code: number, name: string) => json(code, { error: { code: name, message: 'x', request_id: null } })

function deferred(): { promise: Promise<Response>; resolve: (response: Response) => void } {
  let resolve: (response: Response) => void = () => undefined
  const promise = new Promise<Response>((done) => {
    resolve = done
  })
  return { promise, resolve }
}

const fetchMock = vi.fn<typeof fetch>()
let answerA: () => Response | Promise<Response>
let answerB: () => Response | Promise<Response>

const statsCalls = () => fetchMock.mock.calls.map(([path]) => String(path)).filter((path) => path.startsWith('/api/stats'))

function renderAt(path: string, strict = false) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  const app = <RouterProvider router={router} />
  render(strict ? <StrictMode>{app}</StrictMode> : app)
  return router
}

const announced = () => document.getElementById('overview-announcer')!.textContent
const h1 = () => screen.getByRole('heading', { level: 1 })
const current = () => screen.findByTestId('period-current')
const FAILED_TEXT = 'Statistics are unavailable'

beforeEach(() => {
  answerA = () => json(200, statsBody(DATES_A))
  answerB = () => json(200, statsBody(DATES_B))
  fetchMock.mockReset()
  fetchMock.mockImplementation(async (path) => {
    if (path === '/api/limits') return json(200, LIMITS)
    if (path === '/api/stats') return answerA()
    if (path === B_PATH) return answerB()
    if (String(path).startsWith('/api/stats')) return apiError(400, 'invalid_request')
    return json(200, STATUS)
  })
  vi.stubGlobal('fetch', fetchMock)
  window.matchMedia = (() => ({ matches: false, addEventListener: () => undefined, removeEventListener: () => undefined })) as unknown as typeof window.matchMedia
  setSessionExpiredHandler(expire)
  markSignedIn('analyst01')
})

afterEach(() => {
  cleanup()
  markSignedOut()
  setSessionExpiredHandler(null)
  vi.unstubAllGlobals()
})

it('really runs in America/Los_Angeles, so the dates below mean something', () => {
  expect(Intl.DateTimeFormat().resolvedOptions().timeZone).toBe('America/Los_Angeles')
  expect(new Date('2026-12-05T00:00:00Z').getDate()).toBe(4)
})

describe('states', () => {
  it('loading: a status line in a busy panel, the skeleton, no alert, no period', async () => {
    answerA = () => deferred().promise
    renderAt('/overview')
    expect((await screen.findByText('Loading statistics…')).getAttribute('role')).toBe('status')
    expect(document.querySelector('.overview-loading[aria-busy="true"]')).not.toBeNull()
    expect(document.querySelectorAll('.skel')).toHaveLength(4)
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByTestId('period-current')).toBeNull()
  })

  it('loaded: both periods labelled with their dates, in UTC days', async () => {
    renderAt('/overview')
    const line = await current()
    expect(line.closest('div')!.textContent).toBe('Last 7 days29 Nov – 5 Dec 2026 · days counted in UTC')
    expect(screen.getByTestId('period-previous').closest('div')!.textContent).toBe('Previous 7 days22 Nov – 28 Nov 2026')
    expect(announced()).toBe('Overview loaded.')
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('previous period failed: the current period stays, the agreed sentence replaces the second line', async () => {
    answerB = () => apiError(500, 'internal_error')
    renderAt('/overview')
    expect((await current()).textContent).toBe('29 Nov – 5 Dec 2026 · days counted in UTC')
    expect(screen.getByTestId('period-previous').textContent).toBe('Previous period not available.')
    expect(screen.queryByText(/^Previous 7 days/)).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(announced()).toBe('Overview loaded. Previous period not available.')
  })

  it('statistics unavailable: one alert with the title and the sentence, Retry outside it, no period', async () => {
    answerA = () => apiError(500, 'internal_error')
    renderAt('/overview')
    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toBe(`${FAILED_TEXT}The service did not return the statistics. No results were changed.`)
    expect(within(alert).queryByRole('button')).toBeNull()
    expect(screen.getByRole('button', { name: 'Retry' })).toBeTruthy()
    expect(screen.queryByTestId('period-current')).toBeNull()
    expect(statsCalls()).toEqual(['/api/stats'])
    expect(announced()).toBe('')
  })

  it('a malformed A is the unavailable state', async () => {
    answerA = () => json(200, { ...statsBody(DATES_A), total: 999 })
    renderAt('/overview')
    expect((await screen.findByRole('alert')).textContent).toContain(FAILED_TEXT)
  })

  it('no analyses in the period: the periods, then the empty title and sentence; no alert', async () => {
    answerA = () => json(200, statsBody(DATES_A, 0))
    renderAt('/overview')
    expect(await screen.findByRole('heading', { level: 2, name: 'No analyses in the last 7 days' })).toBeTruthy()
    expect(screen.getByText('Figures and charts appear once recordings have been analyzed in this period.')).toBeTruthy()
    expect((await current()).textContent).toBe('29 Nov – 5 Dec 2026 · days counted in UTC')
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('a loaded period with analyses has no empty title', async () => {
    renderAt('/overview')
    await current()
    expect(screen.queryByRole('heading', { level: 2, name: /^No analyses/ })).toBeNull()
  })

  it.each<[string, () => Response]>([
    ['loaded', () => json(200, statsBody(DATES_A))],
    ['empty', () => json(200, statsBody(DATES_A, 0))],
    ['unavailable', () => apiError(500, 'internal_error')],
  ])('%s: the decision-support line and the scope line stay', async (_label, answer) => {
    answerA = answer
    renderAt('/overview')
    await waitFor(() => expect(screen.queryByText('Loading statistics…')).toBeNull())
    expect(screen.getByText('Decision support only:')).toBeTruthy()
    expect(screen.getByText('Operational figures only: no accuracy measurement, no per-analyst figures.')).toBeTruthy()
  })
})

describe('one load per entry', () => {
  it("StrictMode's double effect sends A and B once each", async () => {
    renderAt('/overview', true)
    await current()
    expect(statsCalls()).toEqual(['/api/stats', B_PATH])
  })

  it('leaving and coming back loads once more, starting on the skeleton', async () => {
    const router = renderAt('/overview')
    await current()
    await act(() => router.navigate('/status'))
    answerA = () => deferred().promise
    await act(() => router.navigate('/overview'))
    expect(document.querySelectorAll('.skel')).toHaveLength(4)
    expect(screen.queryByTestId('period-current')).toBeNull()
    expect(statsCalls()).toEqual(['/api/stats', B_PATH, '/api/stats'])
  })

  it('the rail link on /overview sends nothing', async () => {
    renderAt('/overview')
    await current()
    await userEvent.click(within(screen.getByRole('navigation', { name: 'Pages' })).getByRole('link', { name: 'Overview' }))
    await current()
    expect(statsCalls()).toEqual(['/api/stats', B_PATH])
  })

  it('an answer that lands after leaving is ignored', async () => {
    const late = deferred()
    answerA = () => late.promise
    const router = renderAt('/overview')
    await waitFor(() => expect(statsCalls()).toHaveLength(1))
    await act(() => router.navigate('/status'))
    await act(async () => late.resolve(json(200, statsBody(DATES_A))))
    answerA = () => deferred().promise
    await act(() => router.navigate('/overview'))
    expect(document.querySelectorAll('.skel')).toHaveLength(4)
    expect(screen.queryByTestId('period-current')).toBeNull()
  })
})

describe('focus and Retry', () => {
  it('the figures arriving leave focus on the h1', async () => {
    const router = renderAt('/status')
    await screen.findByRole('heading', { level: 1, name: 'System status' })
    await act(() => router.navigate('/overview'))
    expect(document.activeElement).toBe(h1())
    await current()
    expect(document.activeElement).toBe(h1())
  })

  it('Retry moves focus to the h1, shows the skeleton, loads A and B again and shows the periods', async () => {
    answerA = () => apiError(500, 'internal_error')
    renderAt('/overview')
    const retry = await screen.findByRole('button', { name: 'Retry' })
    const pending = deferred()
    answerA = () => pending.promise
    await userEvent.click(retry)
    expect(document.activeElement).toBe(h1())
    expect(document.querySelectorAll('.skel')).toHaveLength(4)
    expect(screen.queryByRole('alert')).toBeNull()
    pending.resolve(json(200, statsBody(DATES_A)))
    await current()
    expect(statsCalls()).toEqual(['/api/stats', '/api/stats', B_PATH])
    expect(document.activeElement).toBe(h1())
    expect(announced()).toBe('Overview loaded.')
  })

  it('Retry that fails again brings the alert back', async () => {
    answerA = () => apiError(500, 'internal_error')
    renderAt('/overview')
    await userEvent.click(await screen.findByRole('button', { name: 'Retry' }))
    await waitFor(() => expect(statsCalls()).toHaveLength(2))
    expect((await screen.findByRole('alert')).textContent).toContain(FAILED_TEXT)
  })
})

describe('the session', () => {
  it('a 401 on A goes to S1 with next=/overview, and shows no failure', async () => {
    answerA = () => apiError(401, 'session_expired')
    const router = renderAt('/overview')
    await waitFor(() => expect(router.state.location.pathname).toBe('/signin'))
    expect(router.state.location.search).toBe('?next=%2Foverview')
    expect(screen.queryByText(FAILED_TEXT)).toBeNull()
  })

  it('a 401 on B goes to S1 too, with no half-loaded page', async () => {
    answerB = () => apiError(401, 'session_expired')
    const router = renderAt('/overview')
    await waitFor(() => expect(router.state.location.pathname).toBe('/signin'))
    expect(screen.queryByText('Previous period not available.')).toBeNull()
  })

  it('an answer after sign-out is dropped', async () => {
    const late = deferred()
    answerA = () => late.promise
    const router = renderAt('/overview')
    await waitFor(() => expect(statsCalls()).toHaveLength(1))
    act(() => markSignedOut())
    await waitFor(() => expect(router.state.location.pathname).toBe('/signin'))
    await act(async () => late.resolve(json(200, statsBody(DATES_A))))
    expect(screen.queryByTestId('period-current')).toBeNull()
    expect(statsCalls()).toEqual(['/api/stats'])
  })
})

describe('step 2: the D67 Enterprise head, stat cards, figures line and mock banner', () => {
  const NAMES = ['Total analyses', 'Likely synthetic', 'Cannot decide', 'Likely authentic']
  const cards = async () => {
    renderAt('/overview')
    await current()
    return [...document.querySelectorAll<HTMLElement>('.stats > .stat')]
  }
  const card = (name: string) => screen.getByRole('region', { name })
  const value = (name: string) => card(name).querySelector('.stat-value')!.textContent
  const foot = (name: string) => card(name).querySelector('.stat-foot')?.textContent ?? null
  const meta = (key: string) => screen.getByTestId(`meta-${key}`).closest('div')!.textContent

  it('the head: subtitle and an "Analyze a recording" button that goes to /analyze', async () => {
    const router = renderAt('/overview')
    await current()
    expect(screen.getByText('Recent analyses and results that need attention. The service computes every figure.')).toBeTruthy()
    await userEvent.click(within(screen.getByRole('main')).getByRole('button', { name: 'Analyze a recording' }))
    expect(router.state.location.pathname).toBe('/analyze')
  })

  it('four cards named by their h2, in the preview order, with the service counts', async () => {
    const found = await cards()
    expect(found.map((region) => within(region).getByRole('heading', { level: 2 }).textContent)).toEqual(NAMES)
    expect(NAMES.map(value)).toEqual(['14', '0', '0', '14'])
  })

  it('footers: the previous total on Total, "of N analyses" on two verdicts, the service share on Cannot decide', async () => {
    await cards()
    expect(NAMES.map(foot)).toEqual(['14 in the previous 7 days', 'of 14 analyses', '0.0% of analyses', 'of 14 analyses'])
  })

  it('previous period failed: Total has no footer; the sentence is in the period line', async () => {
    answerB = () => apiError(500, 'internal_error')
    expect(await cards()).toHaveLength(4)
    expect(foot('Total analyses')).toBeNull()
    expect(screen.getByTestId('period-previous').textContent).toBe('Previous period not available.')
  })

  it('the figures line: today with its UTC day, the median, and the time in the browser zone (09:14Z = 01:14 here)', async () => {
    await cards()
    expect(meta('today')).toBe('Today (5 Dec 2026, UTC day)2 analyses')
    expect(meta('median')).toBe('Median processing time0.84 s')
    expect(meta('asOf')).toBe('Figures as of5 Dec 2026, 01:14 UTC-08:00')
  })

  it('one figure null: "Not available" for that figure only; no alert', async () => {
    answerA = () => json(200, { ...statsBody(DATES_A), median_processing_ms: null })
    await cards()
    expect(meta('median')).toBe('Median processing timeNot available')
    expect(screen.getAllByText('Not available')).toHaveLength(1)
    expect(value('Total analyses')).toBe('14')
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('no analyses in the period: the figures line stays, no cards', async () => {
    answerA = () => json(200, statsBody(DATES_A, 0))
    renderAt('/overview')
    await screen.findByRole('heading', { level: 2, name: 'No analyses in the last 7 days' })
    expect(document.querySelector('.stats')).toBeNull()
    expect(meta('today')).toBe('Today (5 Dec 2026, UTC day)0 analyses')
    expect(meta('median')).toBe('Median processing timeNot available')
  })

  it('mock: the banner on the loaded and the empty state, with no role', async () => {
    renderAt('/overview')
    const text = 'Mock data: the service is running the mock analyzer, so every figure here counts mock results.'
    const banner = (await screen.findByText('Mock data:')).closest('.banner-info')!
    expect(banner.textContent).toBe(text)
    expect(banner.getAttribute('role')).toBeNull()
    cleanup()
    answerA = () => json(200, statsBody(DATES_A, 0))
    renderAt('/overview')
    await screen.findByRole('heading', { level: 2, name: 'No analyses in the last 7 days' })
    expect(screen.getByText('Mock data:')).toBeTruthy()
  })

  it('not mock: no banner', async () => {
    const body = statsBody(DATES_A)
    answerA = () => json(200, { ...body, monitoring_marker: { ...body.monitoring_marker, mock: false } })
    renderAt('/overview')
    await current()
    expect(screen.queryByText('Mock data:')).toBeNull()
  })

  it.each<[string, () => Response | Promise<Response>]>([
    ['loading', () => deferred().promise],
    ['unavailable', () => apiError(500, 'internal_error')],
  ])('%s: no banner, no cards, no figures line', async (_label, answer) => {
    answerA = answer
    renderAt('/overview')
    await screen.findByText(/^(Loading statistics…|Statistics are unavailable)$/)
    expect(screen.queryByText('Mock data:')).toBeNull()
    expect(document.querySelector('.stats')).toBeNull()
    expect(screen.queryByTestId('meta-asOf')).toBeNull()
  })
})

describe('step 3: Needs review (awaiting_note)', () => {
  const idOf = (digit: string) => `req_${digit.repeat(32)}`
  function awaiting(digit: string, prediction: 'synthetic' | 'uncertain', createdAt: string) {
    return {
      analysis: {
        prediction,
        confidence: 0.9,
        risk_level: prediction === 'synthetic' ? 'HIGH' : 'MEDIUM',
        model_version: 'mock',
        profile_version: 'preprocessing-v1',
        policy_version: 'risk-v1',
        request_id: idOf(digit),
        notice: 'Decision support only.',
      },
      created_at: createdAt,
      note: null,
    }
  }
  const RECENT = [awaiting('a', 'synthetic', '2026-12-05T09:14:05Z'), awaiting('b', 'uncertain', '2026-12-04T18:02:00Z')]
  const withAwaiting = (total: number, recent: unknown[]) => () => json(200, { ...statsBody(DATES_A), awaiting_note: { total, recent } })
  const needs = () => screen.findByRole('region', { name: 'Needs review' })
  const items = async () => within(within(await needs()).getByRole('list', { name: 'Most recent results awaiting a note, newest first' })).getAllByRole('listitem')

  it('the card after the stat cards: heading, the period in its definition, the count from awaiting_note.total', async () => {
    answerA = withAwaiting(9, RECENT)
    renderAt('/overview')
    const card = await needs()
    expect(within(card).getByText('Likely synthetic or Cannot decide results from the last 7 days with no analyst note. Not a count of unresolved cases.')).toBeTruthy()
    expect(screen.getByTestId('needs-count').textContent).toBe('Results awaiting a note: 9')
    const order = [...document.querySelectorAll('.stats, .needs')].map((element) => element.className)
    expect(order).toEqual(['stats', 'panel needs'])
  })

  it('one item per awaiting_note.recent, in the service order: request ID, time in the browser zone, verdict pill', async () => {
    answerA = withAwaiting(9, RECENT)
    renderAt('/overview')
    const [first, second] = await items()
    expect(within(first!).getByText(idOf('a'))).toBeTruthy()
    expect(within(first!).getByText('5 Dec 2026, 01:14 UTC-08:00')).toBeTruthy()
    expect(within(first!).getByText('Likely synthetic · HIGH')).toBeTruthy()
    expect(within(second!).getByText(idOf('b'))).toBeTruthy()
    expect(within(second!).getByText('4 Dec 2026, 10:02 UTC-08:00')).toBeTruthy()
    expect(within(second!).getByText('Cannot decide · MEDIUM')).toBeTruthy()
  })

  it('each Review link names its result and opens the stored result', async () => {
    answerA = withAwaiting(9, RECENT)
    const router = renderAt('/overview')
    await items()
    const link = screen.getByRole('link', { name: `Review result ${idOf('b')}` })
    expect(link.getAttribute('href')).toBe(`/history/${idOf('b')}`)
    await userEvent.click(link)
    expect(router.state.location.pathname).toBe(`/history/${idOf('b')}`)
  })

  it('more awaiting than listed: "Showing the 2 most recent of 9."', async () => {
    answerA = withAwaiting(9, RECENT)
    renderAt('/overview')
    expect(within(await needs()).getByText('Showing the 2 most recent of 9.')).toBeTruthy()
  })

  it('all listed: no "Showing" line', async () => {
    answerA = withAwaiting(2, RECENT)
    renderAt('/overview')
    expect(within(await needs()).queryByText(/^Showing/)).toBeNull()
  })

  it('none awaiting: count 0, the sentence, no list; View all in History stays', async () => {
    renderAt('/overview')
    const card = await needs()
    expect(screen.getByTestId('needs-count').textContent).toBe('Results awaiting a note: 0')
    expect(within(card).getByText('Every Likely synthetic or Cannot decide result in the period has a note.')).toBeTruthy()
    expect(within(card).queryByRole('list')).toBeNull()
    expect(within(card).getByRole('link', { name: 'View all in History' })).toBeTruthy()
  })

  it('View all in History opens exactly this set on History: both verdicts, no note, the same 7 days', async () => {
    answerA = withAwaiting(9, RECENT)
    const router = renderAt('/overview')
    const link = within(await needs()).getByRole('link', { name: 'View all in History' })
    const target = '/history?verdict=synthetic&verdict=uncertain&from=2026-11-29&to=2026-12-05&note=missing' // historySearch's order
    expect(link.getAttribute('href')).toBe(target)
    await userEvent.click(link)
    expect(router.state.location.pathname).toBe('/history')
    expect(router.state.location.search).toBe(target.slice('/history'.length))
  })

  it('History reads that link back as the same filter (one format on both pages)', async () => {
    const { readHistoryQuery } = await import('../history/query')
    expect(readHistoryQuery('?verdict=synthetic&verdict=uncertain&note=missing&from=2026-11-29&to=2026-12-05')).toEqual({
      verdict: ['synthetic', 'uncertain'],
      note: 'missing',
      from: '2026-11-29',
      to: '2026-12-05',
    })
  })

  it('no analyses in the period: no Needs review card', async () => {
    answerA = () => json(200, statsBody(DATES_A, 0))
    renderAt('/overview')
    await screen.findByRole('heading', { level: 2, name: 'No analyses in the last 7 days' })
    expect(screen.queryByRole('region', { name: 'Needs review' })).toBeNull()
  })

  it('no request ID or filename is invented: every listed ID is one the service sent', async () => {
    answerA = withAwaiting(9, RECENT)
    renderAt('/overview')
    await items()
    const ids = [...document.querySelectorAll('.queue-id')].map((element) => element.textContent)
    expect(ids).toEqual([idOf('a'), idOf('b')])
  })
})

describe('step 4: Analysis activity (14-day chart)', () => {
  const card = () => screen.findByRole('region', { name: 'Analysis activity' })
  const bars = () => within(screen.getByRole('group', { name: /^Analyses per day, / })).getAllByRole('img')

  it('the card beside Needs review in one grid: chart first, as the preview', async () => {
    renderAt('/overview')
    await card()
    const grid = document.querySelector('.dash-grid')!
    expect([...grid.children].map((child) => child.getAttribute('aria-labelledby'))).toEqual(['activity-h', 'needs-h'])
  })

  it('head: the 14-day range and badge; the summary describes the card', async () => {
    renderAt('/overview')
    const region = await card()
    expect(within(region).getByText('22 Nov – 5 Dec 2026')).toBeTruthy()
    expect(within(region).getByText('14 days')).toBeTruthy()
    const summary = document.getElementById(region.getAttribute('aria-describedby')!)!
    expect(summary.textContent).toBe('Previous 7 days: 14 analyses; last 7 days: 14 analyses. Busiest day: 22 Nov (2 analyses). Days counted in UTC.')
  })

  it('14 focusable bars, previous period first, each with its full label', async () => {
    renderAt('/overview')
    await card()
    const all = bars()
    expect(all).toHaveLength(14)
    expect(all.every((bar) => bar.getAttribute('tabindex') === '0')).toBe(true)
    expect(all[0]!.getAttribute('aria-label')).toBe('22 Nov 2026: 2 analyses; 0 likely synthetic, 0 cannot decide, 2 likely authentic')
    expect(all[13]!.getAttribute('aria-label')).toBe('5 Dec 2026 (today, UTC day): 2 analyses; 0 likely synthetic, 0 cannot decide, 2 likely authentic')
  })

  it('the axis says "Today" under the last bar, and the today bar has its own class', async () => {
    renderAt('/overview')
    await card()
    const labels = [...document.querySelectorAll('.chart-label')].map((label) => label.textContent)
    expect(labels).toEqual(['22', '23', '24', '25', '26', '27', '28', '29', '30', '1', '2', '3', '4', 'Today'])
    expect(document.querySelectorAll('.chart-bar-today')).toHaveLength(1)
  })

  it('Show data table: expands, names the table, and lists the 14 days with period and the three counts', async () => {
    renderAt('/overview')
    const region = await card()
    const toggle = within(region).getByRole('button', { name: 'Show data table' })
    const tableBox = document.getElementById(toggle.getAttribute('aria-controls')!)!
    expect(toggle.getAttribute('aria-expanded')).toBe('false')
    expect(tableBox.hidden).toBe(true)
    await userEvent.click(toggle)
    expect(toggle.getAttribute('aria-expanded')).toBe('true')
    expect(toggle.textContent).toBe('Hide data table')
    expect(tableBox.hidden).toBe(false)
    const table = within(tableBox).getByRole('table', { name: 'Analyses per day by verdict, 22 Nov – 5 Dec 2026' })
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(15)
    expect([...rows[1]!.children].map((cell) => cell.textContent)).toEqual(['22 Nov 2026', 'Previous', '0', '0', '2', '2'])
    expect([...rows[14]!.children].map((cell) => cell.textContent)).toEqual(['5 Dec 2026 (today, UTC day)', 'Last', '0', '0', '2', '2'])
    await userEvent.click(toggle)
    expect(tableBox.hidden).toBe(true)
  })

  it('previous period failed: 7 bars, "7 days", and the summary says why', async () => {
    answerB = () => apiError(500, 'internal_error')
    renderAt('/overview')
    const region = await card()
    expect(bars()).toHaveLength(7)
    expect(within(region).getByText('7 days')).toBeTruthy()
    expect(document.getElementById(region.getAttribute('aria-describedby')!)!.textContent).toContain('(the previous period is not available)')
  })

  it('no analyses in the period: no chart', async () => {
    answerA = () => json(200, statsBody(DATES_A, 0))
    renderAt('/overview')
    await screen.findByRole('heading', { level: 2, name: 'No analyses in the last 7 days' })
    expect(screen.queryByRole('region', { name: 'Analysis activity' })).toBeNull()
  })
})

describe('step 5: Cannot decide rate, verdict distribution, time-zone note', () => {
  const withShares = (current: number | null, previous: number | null) => {
    answerA = () => json(200, { ...statsBody(DATES_A), uncertain_share: current })
    answerB = () => json(200, { ...statsBody(DATES_B), uncertain_share: previous })
  }

  it('the bottom row after the grid: rate first, then distribution, as the preview', async () => {
    renderAt('/overview')
    await screen.findByRole('region', { name: '“Cannot decide” rate' })
    const row = document.querySelector('.row-bottom')!
    expect([...row.children].map((child) => child.getAttribute('aria-labelledby'))).toEqual(['rate-h', 'dist-h'])
    const order = [...document.querySelectorAll('.stats, .dash-grid, .row-bottom')].map((element) => element.className)
    expect(order).toEqual(['stats', 'dash-grid', 'row-bottom'])
  })

  it('rate: both service shares as text, the reference named with its policy version', async () => {
    withShares(0.0125, 0.122)
    renderAt('/overview')
    const card = await screen.findByRole('region', { name: '“Cannot decide” rate' })
    expect(within(card).getByText('Deferral rate on validation data: 9.9% (risk-v1)')).toBeTruthy()
    const rows = [...card.querySelectorAll('.rate-row')].map((row) => row.textContent)
    expect(rows).toEqual(['Previous 7 days12.2% · 0 of 14 analyses', 'Last 7 days1.3% · 0 of 14 analyses'])
    expect(card.querySelector('.ring-text')!.textContent).toBe('1.3%cannot decide')
    expect(card.querySelector('.rate-note')!.textContent).toContain('It is not a live accuracy measurement or a performance target.')
  })

  it('rate: no "10 %" target anywhere on the page', async () => {
    renderAt('/overview')
    await screen.findByRole('region', { name: '“Cannot decide” rate' })
    expect(document.body.textContent).not.toMatch(/target 10|10 ?% target|validation target/i)
  })

  it('rate: Show data table lists both periods and the reference', async () => {
    withShares(0.0125, 0.122)
    renderAt('/overview')
    const card = await screen.findByRole('region', { name: '“Cannot decide” rate' })
    const toggle = within(card).getByRole('button', { name: 'Show data table' })
    await userEvent.click(toggle)
    const rows = within(within(card).getByRole('table')).getAllByRole('row').map((row) => [...row.children].map((cell) => cell.textContent))
    expect(rows).toEqual([
      ['Period', 'Cannot decide', 'Share'],
      ['Previous 7 days', '0 of 14 analyses', '12.2%'],
      ['Last 7 days', '0 of 14 analyses', '1.3%'],
      ['Deferral rate on validation data (risk-v1)', '—', '9.9%'],
    ])
  })

  it('rate: previous period failed → only the last bar', async () => {
    answerB = () => apiError(500, 'internal_error')
    renderAt('/overview')
    const card = await screen.findByRole('region', { name: '“Cannot decide” rate' })
    expect(card.querySelectorAll('.rate-row')).toHaveLength(1)
  })

  it('distribution: the three service counts with their verdict words', async () => {
    renderAt('/overview')
    const card = await screen.findByRole('region', { name: 'Verdict distribution' })
    expect(within(card).getByText('Last 7 days · 14 analyses')).toBeTruthy()
    expect([...card.querySelectorAll('.split-row')].map((row) => row.textContent)).toEqual(['Likely authentic14', 'Cannot decide0', 'Likely synthetic0'])
  })

  it('the open time-zone decision is shown under the periods, on loaded and empty pages', async () => {
    renderAt('/overview')
    await current()
    const note = 'Open product decision: the time zone for counting days is not decided yet; days are counted in UTC for now.'
    expect(document.querySelector('.overview-decision')!.textContent).toBe(note)
    cleanup()
    answerA = () => json(200, statsBody(DATES_A, 0))
    renderAt('/overview')
    await screen.findByRole('heading', { level: 2, name: 'No analyses in the last 7 days' })
    expect(document.querySelector('.overview-decision')!.textContent).toBe(note)
    expect(screen.queryByRole('region', { name: '“Cannot decide” rate' })).toBeNull()
  })
})
