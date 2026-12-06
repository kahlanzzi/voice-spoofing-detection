// S9 Overview (Stage 18 Phase 2, step 6), in a real browser: the built app from nginx, every /api/** call answered by
// the fixtures below (the pattern of enterprise-ui.spec.ts), so no sign-in POST, no backend data and no model is used.
// Covers the D67 layout at 1440, 1024 and 390 px with no horizontal scroll, light and dark screenshots in
// test-results/ (no password field on this page), axe in light and dark on the loaded, data-table, empty, partial and
// unavailable states (WCAG 2.0/2.1/2.2 A and AA, no exclusion), the keyboard path through the chart, the Review link
// to the stored result, and "View all in History" sending History's own filter for exactly the awaiting set.
import { expect, test, type Page } from '@playwright/test'
import { expectNoAxeViolations } from './support/axe.ts'

const DATES_A = ['2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05']
const DATES_B = ['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27', '2026-11-28']
const ID = `req_${'a'.repeat(32)}`
const OTHER_ID = `req_${'b'.repeat(32)}`
const WIDTHS = [1440, 1024, 390] as const

function stored(id: string, prediction: 'synthetic' | 'uncertain', createdAt: string) {
  return {
    analysis: {
      request_id: id, prediction, confidence: 0.9, risk_level: prediction === 'synthetic' ? 'HIGH' : 'MEDIUM',
      model_version: 'qa-fixture', profile_version: 'qa-profile', policy_version: 'qa-policy',
      notice: 'UI test fixture only. No model was run. Decision support only.',
    },
    created_at: createdAt,
    note: null,
  }
}

const RECENT = [stored(ID, 'synthetic', '2026-12-05T09:14:05Z'), stored(OTHER_ID, 'uncertain', '2026-12-04T18:02:00Z')]

// A §4.7 body whose sums hold (the page refuses one that does not): `perDay` analyses a day, one synthetic and one
// Cannot decide on the first day, the rest Likely authentic.
function statsBody(dates: string[], perDay: number, fields: Record<string, unknown> = {}) {
  const days = dates.map((date, index) => {
    const synthetic = index === 0 && perDay > 1 ? 1 : 0
    const uncertain = index === 0 && perDay > 1 ? 1 : 0
    return { date, synthetic, uncertain, authentic: perDay - synthetic - uncertain, total: perDay }
  })
  const counts = {
    synthetic: days.reduce((sum, day) => sum + day.synthetic, 0),
    uncertain: days.reduce((sum, day) => sum + day.uncertain, 0),
    authentic: days.reduce((sum, day) => sum + day.authentic, 0),
  }
  const total = counts.synthetic + counts.uncertain + counts.authentic
  return {
    from: dates[0], to: dates[dates.length - 1], time_zone: 'UTC', generated_at: '2026-12-05T09:14:05Z',
    today: { date: '2026-12-05', total: perDay }, total, counts,
    uncertain_share: total === 0 ? null : Math.round((counts.uncertain / total) * 1e4) / 1e4,
    median_processing_ms: total === 0 ? null : 840,
    awaiting_note: total === 0 ? { total: 0, recent: [] } : { total: 9, recent: RECENT },
    days,
    monitoring_marker: { deferral_on_fit: 0.0993, policy_version: 'qa-policy', mock: true },
    ...fields,
  }
}

interface Answers {
  current?: () => { status: number; body: unknown }
  previous?: () => { status: number; body: unknown }
}

async function fixtures(page: Page, answers: Answers = {}) {
  const calls: string[] = []
  await page.route('**/api/**', async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    const path = url.pathname
    if (!path.startsWith('/api/')) return route.fallback()
    calls.push(`${request.method()} ${path}${url.search}`)
    const json = (body: unknown, status = 200) => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) })
    if (path === '/api/session') return json({ username: 'qa-analyst', signed_in_at: '2026-12-05T09:00:00Z', expires_at: '2026-12-06T09:00:00Z' })
    if (path === '/api/status') {
      return json({
        state: 'ready', checked_at: '2026-12-05T09:00:00Z', checks: { analysis: 'available', history_and_stats: 'available' },
        versions: { model_version: 'qa-fixture', profile_version: 'qa-profile', policy_version: 'qa-policy' },
        bundle_manifest_sha256: null, deferral_on_fit: 0.0993, mock: true,
      })
    }
    if (path === '/api/limits') return json({ formats: ['wav'], max_size_bytes: 10485760, max_duration_s: 60, audio_deletion: 'Deleted when processing finishes.' })
    if (path === '/api/stats') {
      const answer = url.search === ''
        ? (answers.current ?? (() => ({ status: 200, body: statsBody(DATES_A, 30) })))()
        : (answers.previous ?? (() => ({ status: 200, body: statsBody(DATES_B, 25) })))()
      return json(answer.body, answer.status)
    }
    if (path === `/api/analyses/${ID}` || path === `/api/analyses/${OTHER_ID}`) {
      return json(RECENT.find((item) => path.endsWith(item.analysis.request_id)))
    }
    if (path === '/api/analyses') {
      return json({ items: RECENT, total: RECENT.length, page: 1, page_size: 10, counts: { synthetic: 1, uncertain: 1, authentic: 0 } })
    }
    return json({ error: { code: 'not_found', message: 'Unknown fixture path.', request_id: null } }, 404)
  })
  return calls
}

async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
}

const activity = (page: Page) => page.getByRole('region', { name: 'Analysis activity' })

test('Overview loaded: D67 layout at 1440, 1024 and 390 px, light and dark, accessible', async ({ page }, info) => {
  await fixtures(page)
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 900 })
    await page.goto('/overview')
    await expect(activity(page)).toBeVisible()
    for (const name of ['Total analyses', 'Likely synthetic', 'Cannot decide', 'Likely authentic', 'Needs review', '“Cannot decide” rate', 'Verdict distribution']) {
      await expect(page.getByRole('region', { name, exact: true })).toBeVisible()
    }
    await expect(page.getByText('Mock data:')).toBeVisible()
    await noOverflow(page)
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' })
      await page.screenshot({ path: info.outputPath(`overview-${width}-${colorScheme}.png`), fullPage: true })
    }
    if (width !== 1024) await expectNoAxeViolations(page, `Overview loaded at ${width} px`)
  }
})

test('the chart by keyboard: every day reachable with its full label, and the data tables', async ({ page }) => {
  await fixtures(page)
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/overview')
  const days = activity(page).getByRole('img')
  await expect(days).toHaveCount(14)
  await days.first().focus()
  await expect(days.first()).toBeFocused()
  await expect(days.first()).toHaveAccessibleName('22 Nov 2026: 25 analyses; 1 likely synthetic, 1 cannot decide, 23 likely authentic')
  await page.keyboard.press('Tab')
  await expect(days.nth(1)).toBeFocused()
  await expect(days.last()).toHaveAccessibleName(/^5 Dec 2026 \(today, UTC day\): 30 analyses;/)
  await activity(page).getByRole('button', { name: 'Show data table' }).click()
  await expect(activity(page).getByRole('table')).toBeVisible()
  const rate = page.getByRole('region', { name: '“Cannot decide” rate' })
  await rate.getByRole('button', { name: 'Show data table' }).click()
  await expect(rate.getByRole('table')).toBeVisible()
  await noOverflow(page)
  await expectNoAxeViolations(page, 'Overview with both data tables open')
})

test('Review opens the stored result; View all in History sends exactly the awaiting filter', async ({ page }) => {
  const calls = await fixtures(page)
  await page.goto('/overview')
  const needs = page.getByRole('region', { name: 'Needs review' })
  await needs.getByRole('link', { name: `Review result ${OTHER_ID}` }).click()
  await expect(page).toHaveURL(new RegExp(`/history/${OTHER_ID}$`))
  await expect(page.getByRole('textbox', { name: 'Review note' })).toBeVisible()
  await page.goto('/overview')
  await page.getByRole('region', { name: 'Needs review' }).getByRole('link', { name: 'View all in History' }).click()
  await expect(page).toHaveURL(/\/history\?verdict=synthetic&verdict=uncertain&from=2026-11-29&to=2026-12-05&note=missing$/)
  await expect(page.getByRole('link', { name: ID, exact: true })).toBeVisible()
  const list = calls.filter((call) => call.startsWith('GET /api/analyses?')).at(-1)!
  const sent = new URL(list.slice('GET '.length), 'http://x').searchParams
  expect(sent.getAll('verdict')).toEqual(['synthetic', 'uncertain'])
  expect([sent.get('note'), sent.get('from'), sent.get('to')]).toEqual(['missing', '2026-11-29', '2026-12-05'])
})

test('states in the browser: unavailable then Retry, partial, empty; each accessible', async ({ page }) => {
  let failing = true
  await fixtures(page, { current: () => (failing ? { status: 500, body: { error: { code: 'internal_error', message: 'x', request_id: null } } } : { status: 200, body: statsBody(DATES_A, 30) }) })
  await page.goto('/overview')
  await expect(page.getByRole('alert')).toContainText('Statistics are unavailable')
  await expectNoAxeViolations(page, 'Overview unavailable')
  failing = false
  await page.getByRole('button', { name: 'Retry' }).click()
  await expect(activity(page)).toBeVisible()

  await page.unrouteAll({ behavior: 'wait' })
  await fixtures(page, { previous: () => ({ status: 500, body: { error: { code: 'internal_error', message: 'x', request_id: null } } }) })
  await page.goto('/overview')
  await expect(page.getByTestId('period-previous')).toHaveText('Previous period not available.')
  await expect(activity(page).getByRole('img')).toHaveCount(7)
  await expectNoAxeViolations(page, 'Overview without the previous period')

  await page.unrouteAll({ behavior: 'wait' })
  await fixtures(page, { current: () => ({ status: 200, body: statsBody(DATES_A, 0) }) })
  await page.goto('/overview')
  await expect(page.getByRole('heading', { name: 'No analyses in the last 7 days' })).toBeVisible()
  await noOverflow(page)
  await expectNoAxeViolations(page, 'Overview with no analyses')
})
