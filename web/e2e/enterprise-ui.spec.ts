// Isolated D67 UI fixtures only: no backend, audio decoding, real model or registry is used here.
import { expect, test, type Page } from '@playwright/test'
import { expectNoAxeViolations } from './support/axe.ts'
import { wav } from './support/wav.ts'

const ID = `req_${'a'.repeat(32)}`
const OTHER_ID = `req_${'b'.repeat(32)}`
const analysis = {
  request_id: ID, prediction: 'uncertain', confidence: 0.99, risk_level: 'MEDIUM', model_version: 'qa-fixture',
  profile_version: 'qa-profile', policy_version: 'qa-policy', notice: 'UI test fixture only. No model was run. Decision support only.',
  spoof_probability: 0.9900001, threshold: 0.63349, uncertain_band: [0.63349 - 0.3635, 0.63349 + 0.3635],
  policy_provenance: { threshold: 0.63349, half_width: 0.3635, target_deferral: 0.1, deferral_on_fit: 0.09, n_spoof_fit: 669, n_bonafide_fit: 660, model_version: 'qa-fixture', bundle_manifest_sha256: 'a'.repeat(64) },
  windows: [{ index: 0, start_s: 0, end_s: 2, p: null, label: 'no_speech' }, { index: 1, start_s: 2, end_s: 4, p: 0.9900001, label: 'uncertain' }],
}
type Note = { text: string; updated_at: string; updated_by: string }

async function fixtures(page: Page) {
  const notes = new Map<string, Note>([[OTHER_ID, { text: 'Reviewed fixture.', updated_at: '2026-12-05T10:00:00Z', updated_by: 'qa-analyst' }]])
  const calls: string[] = []
  await page.route('**/api/**', async (route) => {
    const request = route.request(); const url = new URL(request.url()); const path = url.pathname
    if (!path.startsWith('/api/')) return route.fallback()
    calls.push(`${request.method()} ${url.pathname}${url.search}`)
    const json = (body: unknown, status = 200) => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) })
    if (path === '/api/session') return json({ username: 'qa-analyst', signed_in_at: '2026-12-05T09:00:00Z', expires_at: '2026-12-06T09:00:00Z' })
    if (path === '/api/status') return json({ state: 'ready', checked_at: '2026-12-05T09:00:00Z', checks: { analysis: 'available', history_and_stats: 'available' }, versions: { model_version: 'qa-fixture', profile_version: 'qa-profile', policy_version: 'qa-policy' }, bundle_manifest_sha256: 'a'.repeat(64), deferral_on_fit: 0.09, mock: false })
    if (path === '/api/limits') return json({ formats: ['wav'], max_size_bytes: 10485760, max_duration_s: 60, audio_deletion: 'Deleted when processing finishes.' })
    if (path === '/api/analyses' && request.method() === 'POST') return json(analysis, 201)
    if (path.endsWith('/note') && request.method() === 'PUT') {
      const id = path.split('/').at(-2)!
      const text = (request.postDataJSON() as { text: string }).text.trim()
      if (text) notes.set(id, { text, updated_at: '2026-12-05T11:00:00Z', updated_by: 'qa-analyst' })
      else notes.delete(id)
      return json({ note: notes.get(id) ?? null })
    }
    if (path === `/api/analyses/${ID}` || path === `/api/analyses/${OTHER_ID}`) {
      const id = path.split('/').at(-1)!
      return json({ analysis: { ...analysis, request_id: id }, created_at: '2026-12-05T10:00:00Z', note: notes.get(id) ?? null })
    }
    if (path === '/api/analyses') {
      let ids = [ID, OTHER_ID]
      const note = url.searchParams.get('note'); const q = url.searchParams.get('q')
      if (note) ids = ids.filter((id) => notes.has(id) === (note === 'present'))
      if (q) ids = ids.filter((id) => id.includes(q))
      const counts = { synthetic: 0, uncertain: ids.length, authentic: 0 }
      const verdict = url.searchParams.getAll('verdict')
      if (verdict.length && !verdict.includes('uncertain')) ids = []
      const total = ids.length; const pageNumber = Number(url.searchParams.get('page') ?? 1); const pageSize = Number(url.searchParams.get('page_size') ?? 10)
      const summary = Object.fromEntries(Object.entries(analysis).filter(([key]) => key !== 'windows'))
      return json({ items: ids.slice((pageNumber - 1) * pageSize, pageNumber * pageSize).map((id) => ({ analysis: { ...summary, request_id: id }, created_at: '2026-12-05T10:00:00Z', note: notes.get(id) ?? null })), total, page: pageNumber, page_size: pageSize, counts })
    }
    return json({ error: { code: 'not_found', message: 'Unknown fixture path.', request_id: null } }, 404)
  })
  return calls
}

async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
}

test('Enterprise upload and real-response-shaped Result, responsive and accessible', async ({ page }, info) => {
  await fixtures(page); await page.goto('/analyze')
  await expect(page.getByRole('button', { name: 'Choose recording' })).toBeEnabled()
  await noOverflow(page)
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' })
    await page.screenshot({ path: info.outputPath(`analyze-${colorScheme}.png`), fullPage: true })
  }
  await expectNoAxeViolations(page, 'Enterprise upload')
  await page.locator('#file-input').setInputFiles({ name: 'private-caller-name.wav', mimeType: 'audio/wav', buffer: wav(4) })
  await expect(page.getByRole('button', { name: 'Analyze recording' })).toBeEnabled()
  await expect(page.locator('body')).not.toContainText('private-caller-name')
  await page.getByRole('button', { name: 'Analyze recording' }).click()
  await expect(page.getByRole('heading', { name: 'Cannot decide', exact: true })).toBeVisible()
  for (const value of ['0.270', '0.633', '0.997']) await expect(page.locator('.board-labels > span').filter({ hasText: value })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Audio windows' }).getByText('No speech', { exact: true })).toBeVisible()
  await noOverflow(page)
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' })
    await page.screenshot({ path: info.outputPath(`result-${colorScheme}.png`), fullPage: true })
  }
  await expectNoAxeViolations(page, 'Enterprise Result with policy and no-speech timeline')
})

test('History note filter, saved detail, note save and Back retain the URL', async ({ page }, info) => {
  const calls = await fixtures(page)
  await page.goto('/history?note=missing&page_size=1')
  await expect(page.getByRole('link', { name: ID, exact: true })).toBeVisible()
  await expect(page.getByRole('link', { name: OTHER_ID, exact: true })).toHaveCount(0)
  await noOverflow(page)
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' })
    await page.screenshot({ path: info.outputPath(`history-${colorScheme}.png`), fullPage: true })
  }
  await expectNoAxeViolations(page, 'Enterprise History')
  await page.getByRole('link', { name: ID, exact: true }).click()
  await expect(page.getByRole('textbox', { name: 'Review note' })).toBeVisible()
  await page.getByRole('textbox', { name: 'Review note' }).fill('Verified through a trusted channel.')
  await page.getByRole('button', { name: 'Save note' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Note saved.' })).toBeVisible()
  expect(calls.filter((call) => call.startsWith('PUT '))).toHaveLength(1)
  await page.getByRole('link', { name: 'Back to History', exact: true }).click()
  await expect(page).toHaveURL(/\/history\?note=missing&page_size=1$/)
  await expect(page.getByRole('heading', { name: 'No matching results' })).toBeVisible()
  await page.getByRole('combobox', { name: /^Analyst note/ }).selectOption('present')
  await page.getByRole('button', { name: 'Apply filters' }).click()
  await expect(page.getByRole('link', { name: ID, exact: true })).toBeVisible()
})

test('browser Back restores History page and filters', async ({ page }) => {
  await fixtures(page); await page.goto('/history?page_size=1')
  await page.getByRole('link', { name: 'Next', exact: true }).click()
  await expect(page.getByRole('link', { name: OTHER_ID, exact: true })).toBeVisible()
  await page.getByRole('link', { name: OTHER_ID, exact: true }).click()
  await expect(page.getByRole('textbox', { name: 'Review note' })).toHaveValue('Reviewed fixture.')
  await page.goBack()
  await expect(page.getByText('Showing 2–2 of 2')).toBeVisible()
  await expect(page.getByRole('link', { name: OTHER_ID, exact: true })).toBeVisible()
})

test('browser Back restores the History scroll position', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 480 })
  await fixtures(page); await page.goto('/history')
  const link = page.getByRole('link', { name: OTHER_ID, exact: true })
  await link.scrollIntoViewIfNeeded()
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0)
  const previous = await page.evaluate(() => window.scrollY)
  // Dispatch without pointer-focus scrolling changing the position under test.
  await link.dispatchEvent('click')
  await expect(page.getByRole('textbox', { name: 'Review note' })).toBeVisible()
  await page.goBack()
  await expect(link).toBeVisible()
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeCloseTo(previous, 0)
})
