import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// A fresh module per test (vi.resetModules), as in history.test.ts: the session store and the client come from the same
// fresh registry, so the subscription is fresh too.

type Stats = typeof import('./stats')
type Session = typeof import('../session/session')
type Client = typeof import('../api/client')

let stats: Stats
let session: Session
let client: Client
let fetchMock: ReturnType<typeof vi.fn<typeof fetch>>

type Body = Record<string, unknown>

const idOf = (digit: string) => `req_${digit.repeat(32)}`

function stored(digit: string, prediction = 'uncertain', note: unknown = null): Body {
  return {
    analysis: {
      prediction,
      confidence: 0.6,
      risk_level: 'MEDIUM',
      model_version: 'mock',
      profile_version: 'preprocessing-v1',
      policy_version: 'risk-v1',
      request_id: idOf(digit),
      notice: 'Decision support only.',
    },
    created_at: '2026-12-05T09:14:05Z',
    note,
  }
}

const DATES_A = ['2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05']
const DATES_B = ['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-11-28']

const day = (date: string, synthetic = 0, uncertain = 0, authentic = 0) => ({ date, synthetic, uncertain, authentic, total: synthetic + uncertain + authentic })

// The §4.7 example, made consistent: 7 days, the sums match, today is the day of generated_at.
function statsBody(dates = DATES_A): Body {
  const days = dates.map((date, index) => day(date, index === 0 ? 1 : 0, index === 6 ? 2 : 0, 3))
  return {
    from: dates[0],
    to: dates[dates.length - 1],
    time_zone: 'UTC',
    generated_at: '2026-12-05T09:14:05Z',
    today: { date: '2026-12-05', total: 5 },
    total: 24,
    counts: { synthetic: 1, uncertain: 2, authentic: 21 },
    uncertain_share: 0.0833,
    median_processing_ms: 840,
    awaiting_note: { total: 3, recent: [stored('a'), stored('b', 'synthetic'), stored('c')] },
    days,
    monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'risk-v1', mock: true },
  }
}

const A = statsBody()
const B = statsBody(DATES_B)
const B_PATH = '/api/stats?from=2026-11-22&to=2026-11-28'

const json = (code: number, body: unknown) => new Response(JSON.stringify(body), { status: code, headers: { 'Content-Type': 'application/json' } })
const apiError = (code: number, name: string) => json(code, { error: { code: name, message: 'x', request_id: null } })
const without = (object: Body, key: string): Body => Object.fromEntries(Object.entries(object).filter(([name]) => name !== key))
const paths = () => fetchMock.mock.calls.map(([path]) => String(path))

function deferred(): { promise: Promise<Response>; resolve: (response: Response) => void } {
  let resolve: (response: Response) => void = () => undefined
  const promise = new Promise<Response>((done) => {
    resolve = done
  })
  return { promise, resolve }
}

beforeEach(async () => {
  vi.resetModules()
  fetchMock = vi.fn<typeof fetch>()
  vi.stubGlobal('fetch', fetchMock)
  stats = await import('./stats')
  session = await import('../session/session')
  client = await import('../api/client')
  client.setSessionExpiredHandler(session.expire)
  session.markSignedIn('analyst01')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('parseStats: a valid body', () => {
  it('keeps every §4.7 field, rebuilt as given', () => {
    expect(stats.parseStats(A)).toEqual(A)
  })

  it('drops a field the contract does not have', () => {
    expect(stats.parseStats({ ...A, accuracy: 0.99 })).toEqual(A)
  })

  it('accepts null uncertain_share and median_processing_ms (one figure unavailable)', () => {
    const body = { ...A, uncertain_share: null, median_processing_ms: null }
    expect(stats.parseStats(body)).toEqual(body)
  })

  it('accepts an empty period: total 0, zeros every day, null figures, no awaiting results', () => {
    const body = {
      ...A,
      today: { date: '2026-12-05', total: 0 },
      total: 0,
      counts: { synthetic: 0, uncertain: 0, authentic: 0 },
      uncertain_share: null,
      median_processing_ms: null,
      awaiting_note: { total: 0, recent: [] },
      days: DATES_A.map((date) => day(date)),
    }
    expect(stats.parseStats(body)).toEqual(body)
  })

  it('accepts another time_zone as given (the label shows it)', () => {
    expect(stats.parseStats({ ...A, time_zone: 'Africa/Tunis' })?.time_zone).toBe('Africa/Tunis')
  })

  it('with expected dates: accepts exactly that period and nothing else', () => {
    expect(stats.parseStats(B, { from: '2026-11-22', to: '2026-11-28' })).toEqual(B)
    expect(stats.parseStats(A, { from: '2026-11-22', to: '2026-11-28' })).toBeNull()
  })
})

describe('parseStats: a malformed body is refused whole', () => {
  const days = A.days as Body[]
  it.each<[string, unknown]>([
    ['not an object', [A]],
    ['null', null],
    ['from missing', without(A, 'from')],
    ['from not a date', { ...A, from: '2026-11-31' }],
    ['to before from', { ...A, from: '2026-12-06' }],
    ['time_zone empty', { ...A, time_zone: '' }],
    ['generated_at with milliseconds', { ...A, generated_at: '2026-12-05T09:14:05.000Z' }],
    ['today not the day of generated_at', { ...A, today: { date: '2026-12-04', total: 5 } }],
    ['today.total negative', { ...A, today: { date: '2026-12-05', total: -1 } }],
    ['total a string', { ...A, total: '24' }],
    ['total not the sum of counts', { ...A, total: 25 }],
    ['a count fractional', { ...A, counts: { synthetic: 1.5, uncertain: 2, authentic: 20.5 } }],
    ['uncertain_share above 1', { ...A, uncertain_share: 1.2 }],
    ['uncertain_share a string', { ...A, uncertain_share: '8%' }],
    ['uncertain_share missing', without(A, 'uncertain_share')],
    ['median negative', { ...A, median_processing_ms: -1 }],
    ['median fractional', { ...A, median_processing_ms: 840.5 }],
    ['a day missing', { ...A, days: days.slice(1) }],
    ['an extra day', { ...A, days: [...days, day('2026-12-06')] }],
    ['days out of order', { ...A, days: [days[1], days[0], ...days.slice(2)] }],
    ['a day with a wrong total', { ...A, days: [{ ...days[0], total: 9 }, ...days.slice(1)] }],
    ['days that do not add up to counts', { ...A, days: [day(DATES_A[0]!, 0, 0, 4), ...days.slice(1)] }],
    ['awaiting_note.recent of 7', { ...A, awaiting_note: { total: 7, recent: ['a', 'b', 'c', 'd', 'e', 'f', '1'].map((digit) => stored(digit)) } }],
    ['awaiting_note.recent longer than total', { ...A, awaiting_note: { total: 1, recent: [stored('a'), stored('b')] } }],
    ['awaiting_note.recent empty with total > 0', { ...A, awaiting_note: { total: 2, recent: [] } }],
    ['an awaiting result that is authentic', { ...A, awaiting_note: { total: 1, recent: [stored('a', 'authentic')] } }],
    ['an awaiting result that has a note', { ...A, awaiting_note: { total: 1, recent: [stored('a', 'uncertain', { text: 'x', updated_at: '2026-12-05T10:00:00Z', updated_by: 'analyst01' })] } }],
    ['an awaiting result with a bad request ID', { ...A, awaiting_note: { total: 1, recent: [{ ...stored('a'), analysis: { ...(stored('a').analysis as Body), request_id: 'req_x' } }] } }],
    ['deferral_on_fit above 1', { ...A, monitoring_marker: { deferral_on_fit: 9.93, policy_version: 'risk-v1', mock: true } }],
    ['policy_version empty', { ...A, monitoring_marker: { deferral_on_fit: 0.0993, policy_version: '', mock: true } }],
    ['mock a string', { ...A, monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'risk-v1', mock: 'true' } }],
  ])('%s', (_label, body) => {
    expect(stats.parseStats(body)).toBeNull()
  })
})

describe('loadOverview: the two calls', () => {
  it('A with no dates, then B for the 7 days before A, in that order; both kept', async () => {
    fetchMock.mockResolvedValueOnce(json(200, A)).mockResolvedValueOnce(json(200, B))
    expect(await stats.loadOverview()).toEqual({ status: 'ready', current: A, previous: B })
    expect(paths()).toEqual(['/api/stats', B_PATH])
    expect(fetchMock.mock.calls.every(([, init]) => (init?.method ?? 'GET') === 'GET')).toBe(true)
  })

  it('B is sent only after A has answered', async () => {
    const first = deferred()
    fetchMock.mockReturnValueOnce(first.promise).mockResolvedValueOnce(json(200, B))
    const load = stats.loadOverview()
    await Promise.resolve()
    expect(paths()).toEqual(['/api/stats'])
    first.resolve(json(200, A))
    await load
    expect(paths()).toEqual(['/api/stats', B_PATH])
  })

  it('B follows A’s dates, not the browser clock', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2030-01-01T00:00:00Z'))
    try {
      fetchMock.mockResolvedValueOnce(json(200, A)).mockResolvedValueOnce(json(200, B))
      await stats.loadOverview()
      expect(paths()[1]).toBe(B_PATH)
    } finally {
      vi.useRealTimers()
    }
  })

  it.each<[string, () => Response | Promise<Response>]>([
    ['500', () => apiError(500, 'internal_error')],
    ['400', () => apiError(400, 'invalid_request')],
    ['a malformed 200', () => json(200, { ...B, total: 99 })],
    ['a 200 for other dates', () => json(200, A)],
    ['a network failure', () => Promise.reject(new TypeError('Failed to fetch'))],
  ])('B failed (%s) → ready with previous null; A kept', async (_label, answerB) => {
    fetchMock.mockResolvedValueOnce(json(200, A)).mockImplementationOnce(async () => answerB())
    expect(await stats.loadOverview()).toEqual({ status: 'ready', current: A, previous: null })
  })

  it.each<[string, () => Response | Promise<Response>]>([
    ['500', () => apiError(500, 'internal_error')],
    ['a malformed 200', () => json(200, without(A, 'days'))],
    ['a 200 that is not JSON', () => new Response('<!doctype html>', { status: 200 })],
    ['a network failure', () => Promise.reject(new TypeError('Failed to fetch'))],
  ])('A failed (%s) → failed, and B is not sent', async (_label, answerA) => {
    fetchMock.mockImplementationOnce(async () => answerA())
    expect(await stats.loadOverview()).toEqual({ status: 'failed' })
    expect(paths()).toEqual(['/api/stats'])
  })

  it('A whose period has no previous one (starts 0000-01-01) → ready, previous null, B not sent', async () => {
    const early = ['0000-01-01', '0000-01-02', '0000-01-03', '0000-01-04', '0000-01-05', '0000-01-06', '0000-01-07']
    const body = { ...statsBody(early), generated_at: '2026-12-05T09:14:05Z' }
    fetchMock.mockResolvedValueOnce(json(200, body))
    expect(await stats.loadOverview()).toEqual({ status: 'ready', current: body, previous: null })
    expect(paths()).toEqual(['/api/stats'])
  })
})

describe('loadOverview: sharing and the session', () => {
  it('concurrent calls share one load (StrictMode’s second effect sends nothing)', async () => {
    fetchMock.mockResolvedValueOnce(json(200, A)).mockResolvedValueOnce(json(200, B))
    const [first, second] = await Promise.all([stats.loadOverview(), stats.loadOverview()])
    expect(first).toBe(second)
    expect(paths()).toEqual(['/api/stats', B_PATH])
  })

  it('a call after the load ended sends again (Retry, a new entry)', async () => {
    fetchMock.mockImplementation(async (path) => json(200, String(path) === '/api/stats' ? A : B))
    await stats.loadOverview()
    await stats.loadOverview()
    expect(paths()).toEqual(['/api/stats', B_PATH, '/api/stats', B_PATH])
  })

  it('401 on A → null, the session expires, B is not sent', async () => {
    fetchMock.mockResolvedValueOnce(apiError(401, 'session_expired'))
    expect(await stats.loadOverview()).toBeNull()
    expect(session.getSnapshot()).toEqual({ status: 'signedOut', reason: 'expired' })
    expect(paths()).toEqual(['/api/stats'])
  })

  it('401 on B → null (not a ready page with a missing period), the session expires', async () => {
    fetchMock.mockResolvedValueOnce(json(200, A)).mockResolvedValueOnce(apiError(401, 'session_expired'))
    expect(await stats.loadOverview()).toBeNull()
    expect(session.getSnapshot()).toEqual({ status: 'signedOut', reason: 'expired' })
  })

  it('sign-out while A is in flight → null, and B is never sent', async () => {
    const first = deferred()
    fetchMock.mockReturnValueOnce(first.promise)
    const load = stats.loadOverview()
    session.markSignedOut()
    first.resolve(json(200, A))
    expect(await load).toBeNull()
    expect(paths()).toEqual(['/api/stats'])
  })

  it('sign-out while B is in flight → null', async () => {
    const second = deferred()
    fetchMock.mockResolvedValueOnce(json(200, A)).mockReturnValueOnce(second.promise)
    const load = stats.loadOverview()
    await vi.waitFor(() => expect(paths()).toHaveLength(2))
    session.markSignedOut()
    second.resolve(json(200, B))
    expect(await load).toBeNull()
  })

  it('after a sign-out, the next sign-in starts a load of its own', async () => {
    const first = deferred()
    fetchMock.mockReturnValueOnce(first.promise)
    const stale = stats.loadOverview()
    session.markSignedOut()
    session.markSignedIn('analyst01')
    fetchMock.mockResolvedValueOnce(json(200, A)).mockResolvedValueOnce(json(200, B))
    const fresh = stats.loadOverview()
    expect(fresh).not.toBe(stale)
    expect(await fresh).toEqual({ status: 'ready', current: A, previous: B })
    first.resolve(json(200, A))
    expect(await stale).toBeNull()
  })

  it('no request on import', async () => {
    vi.resetModules()
    fetchMock.mockClear()
    await import('./stats')
    expect(fetchMock).not.toHaveBeenCalled()
  })
})
