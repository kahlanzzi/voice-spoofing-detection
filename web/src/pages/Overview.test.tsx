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
