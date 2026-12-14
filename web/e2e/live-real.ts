// Opt-in real-bundle L2 smoke check. Separate from the mock-backed e2e suite:
// never runs CI's destructive outage/lockout specs or touches an existing store.
// Uses a generated fake microphone, not hardware, people or corpus recordings.
import { execFileSync } from 'node:child_process'
import { mkdtemp, mkdir, readFile, writeFile, unlink, rmdir } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { dirname, isAbsolute, join, relative, resolve, sep } from 'node:path'
import assert from 'node:assert/strict'
import { chromium, type Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { WCAG_TAGS } from './support/axe.ts'
import { parseLiveMessage, type LiveServerMessage } from '../src/live/protocol.ts'

interface CaptureProbe { calls: number; tracks: MediaStreamTrack[]; sockets: WebSocket[] }
declare global { interface Window { __liveAcceptance: CaptureProbe } }

const REPO = resolve(import.meta.dirname, '../..')
if (process.versions.node !== '26.13.0') throw new Error('Use the project-pinned Node 26.13.0')
const base = new URL(process.env.VSD_LIVE_CHECK_URL ?? 'http://127.0.0.1:8127')
const username = process.env.VSD_LIVE_CHECK_USER ?? ''
const password = process.env.VSD_LIVE_CHECK_PASSWORD ?? ''
const destination = process.env.VSD_LIVE_CHECK_OUT ?? ''
if (!['localhost', '127.0.0.1', '[::1]'].includes(base.hostname) ||
  !['http:', 'https:'].includes(base.protocol) || base.username || base.password || base.pathname !== '/' || base.search || base.hash) {
  throw new Error('Real Live Check verification requires a loopback-only origin')
}
if (!/^live-smoke(?:-[a-z0-9]+)?$/.test(username) || password.length < 15) {
  throw new Error('Provide a disposable live-smoke account and its password through environment variables')
}
const out = resolve(destination)
const local = relative(REPO, out)
if (!isAbsolute(destination) || (!local.startsWith('..' + sep) && local !== '..')) {
  throw new Error('VSD_LIVE_CHECK_OUT must be a new absolute folder outside the repository')
}
await mkdir(out) // Never overwrite earlier evidence.
const commit = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: REPO, encoding: 'utf8' }).trim()
const dirty = execFileSync('git', ['status', '--porcelain'], { cwd: REPO, encoding: 'utf8' }).trim().length > 0
const config = await readFile(join(REPO, 'configs/api.bundle.yaml'), 'utf8')
const expectedManifest = /^bundle_manifest_sha256: ([0-9a-f]{64})$/m.exec(config)?.[1]
assert.ok(expectedManifest, 'No configured real-bundle manifest pin')
const fixtureDir = await mkdtemp(join(tmpdir(), 'vsd-live-generated-'))
const fixture = join(fixtureDir, 'input.wav')
const sampleRate = 48000
const samples = sampleRate * 30
const wave = Buffer.alloc(44 + samples * 2)
wave.write('RIFF'); wave.writeUInt32LE(wave.length - 8, 4); wave.write('WAVEfmt ', 8)
wave.writeUInt32LE(16, 16); wave.writeUInt16LE(1, 20); wave.writeUInt16LE(1, 22)
wave.writeUInt32LE(sampleRate, 24); wave.writeUInt32LE(sampleRate * 2, 28)
wave.writeUInt16LE(2, 32); wave.writeUInt16LE(16, 34); wave.write('data', 36)
wave.writeUInt32LE(samples * 2, 40)
for (let index = 0; index < samples; index++) {
  const t = index / sampleRate
  const value = .18 * (Math.sin(2 * Math.PI * 220 * t) + .4 * Math.sin(2 * Math.PI * 660 * t)) * (.8 + .2 * Math.sin(2 * Math.PI * 3 * t))
  wave.writeInt16LE(Math.round(value * 32767), 44 + index * 2)
}
await writeFile(fixture, wave)
const checks: string[] = []
const frames: LiveServerMessage[] = []
const wireErrors: string[] = []
const consoleErrors: string[] = []
const result: Record<string, unknown> = {
  source_commit: commit, working_tree_dirty: dirty, origin: base.origin, node_version: process.version,
  started_utc: new Date().toISOString(), fixture: 'generated 48 kHz tone via Chromium fake microphone',
  scope: 'real-bundle transport/lifecycle, not model accuracy, hardware microphone or production acceptance',
  checks,
}
let browser: Awaited<ReturnType<typeof chromium.launch>> | undefined
async function captureEnded(page: Page): Promise<void> {
  await page.waitForFunction(() => window.__liveAcceptance.tracks.every((track) => track.readyState === 'ended'))
}
async function listening(page: Page): Promise<void> {
  await page.waitForFunction(() => ['listening', 'error'].includes(document.querySelector('[data-phase]')?.getAttribute('data-phase') ?? ''))
  assert.equal(await page.locator('[data-phase]').getAttribute('data-phase'), 'listening', await page.locator('.live-status').innerText())
}
try {
  browser = await chromium.launch({ headless: true, args: [
    '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
    '--use-file-for-fake-audio-capture=' + fixture,
  ] })
  result.browser_version = browser.version()
  const context = await browser.newContext({ baseURL: base.origin, permissions: ['microphone'], viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce' })
  const login = await context.request.post('/api/session', { headers: { Origin: base.origin }, data: { username, password } })
  assert.equal(login.status(), 200, 'Disposable test account sign-in failed')
  const statusResponse = await context.request.get('/api/status')
  assert.equal(statusResponse.status(), 200)
  const status = await statusResponse.json() as { mock: boolean; bundle_manifest_sha256: string; versions: unknown }
  assert.equal(status.mock, false, 'Real-bundle smoke check refuses mock results')
  assert.equal(status.bundle_manifest_sha256, expectedManifest)
  result.bundle_manifest_sha256 = status.bundle_manifest_sha256
  result.versions = status.versions
  await context.addInitScript(() => {
    window.__liveAcceptance = { calls: 0, tracks: [], sockets: [] }
    const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices)
    navigator.mediaDevices.getUserMedia = async (constraints) => {
      window.__liveAcceptance.calls++
      const stream = await original(constraints)
      window.__liveAcceptance.tracks.push(...stream.getTracks())
      return stream
    }
    const Socket = window.WebSocket
    window.WebSocket = class extends Socket {
      constructor(url: string | URL, protocols?: string | string[]) {
        super(url, protocols)
        window.__liveAcceptance.sockets.push(this)
      }
    }
  })
  const page = await context.newPage()
  page.on('console', (message) => { if (/content security policy|refused to/i.test(message.text())) consoleErrors.push(message.text()) })
  page.on('websocket', (socket) => socket.on('framereceived', (event) => {
    try {
      if (typeof event.payload !== 'string') throw new Error('Unexpected binary server frame')
      frames.push(parseLiveMessage(event.payload))
    } catch { wireErrors.push('Invalid live server message') }
  }))
  await page.goto('/live')
  await page.getByRole('heading', { name: 'Live check', level: 1, exact: true }).waitFor()
  const start = page.getByRole('button', { name: 'Start live check', exact: true })
  assert.equal(await start.isEnabled(), false)
  assert.equal(await page.evaluate(() => window.__liveAcceptance.calls), 0)
  await page.getByRole('checkbox', { name: /permission to analyze this call/ }).check()
  assert.equal(await page.evaluate(() => window.__liveAcceptance.calls), 0)
  checks.push('Consent alone never requests a microphone or live connection')
  await start.click()
  await listening(page)
  await page.waitForFunction(() => document.querySelectorAll('.live-window-list li').length >= 5)
  assert.equal(frames[0]?.type, 'ready')
  const windows = frames.filter((message) => message.type === 'window_update')
  assert.ok(windows.length >= 5)
  for (const [index, message] of windows.entries()) {
    assert.equal(message.window.index, index)
    assert.equal(message.bundle_manifest_sha256, expectedManifest)
    if (index < 2) assert.equal(message.running_result, null)
  }
  assert.ok(windows.at(-1)?.running_result, 'Generated input did not produce three kept energy-filter windows')
  checks.push('Real F5 handshake, ordered windows and server warm-up verified')
  await page.getByRole('button', { name: 'Stop', exact: true }).click()
  await page.getByText('Complete', { exact: true }).waitFor()
  await captureEnded(page)
  const final = frames.find((message) => message.type === 'final')
  assert.ok(final && final.type === 'final')
  const last = frames.filter((message) => message.type === 'window_update').at(-1)
  assert.deepEqual(final.running_result, last?.running_result)
  assert.equal(final.windows_total, frames.filter((message) => message.type === 'window_update').length)
  result.completed_windows = final.windows_total
  result.kept_windows = final.windows_kept
  checks.push('Stop releases every capture track and shows the matching server final')
  for (const theme of ['light', 'dark']) {
    await page.setViewportSize({ width: 1440, height: 1000 })
    await page.getByRole('combobox', { name: 'Theme', exact: true }).selectOption(theme)
    for (const width of [1440, 1024, 390]) {
      await page.setViewportSize({ width, height: 1000 })
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${theme} ${width}: horizontal overflow`)
      const audit = await new AxeBuilder({ page }).withTags([...WCAG_TAGS]).analyze()
      assert.deepEqual(audit.violations.map((v) => v.id), [], `${theme} ${width}: axe violations`)
      // Authenticated Live Check only, never the password page. Traces/video stay off.
      if (process.env.VSD_LIVE_CHECK_SCREENSHOTS === '1') await page.screenshot({ path: join(out, `live-${theme}-${width}.png`), fullPage: true })
    }
  }
  checks.push('1440/1024/390 light and dark: no overflow; axe WCAG A/AA passed')
  // Model a 1440-physical-pixel desktop at 200%: 720 CSS pixels, DPR 2.
  // This checks actual viewport/DPR reflow, not browser-chrome zoom or text-only scaling.
  const emulation = await context.newCDPSession(page)
  await emulation.send('Emulation.setDeviceMetricsOverride', { width: 720, height: 500, deviceScaleFactor: 2, mobile: false })
  const density = await page.evaluate(() => ({ width: innerWidth, dpr: devicePixelRatio, scroll: document.documentElement.scrollWidth }))
  assert.equal(density.width, 720)
  assert.equal(density.dpr, 2)
  assert.ok(density.scroll <= density.width, '720 CSS px / DPR 2: horizontal overflow')
  if (process.env.VSD_LIVE_CHECK_SCREENSHOTS === '1') await page.screenshot({ path: join(out, 'live-dark-720-dpr2.png'), fullPage: true })
  await emulation.send('Emulation.clearDeviceMetricsOverride')
  await emulation.detach()
  checks.push('High-density desktop reflow verified at 720 CSS px / DPR 2; not manual browser zoom')
  await page.setViewportSize({ width: 1440, height: 1000 })
  await page.getByRole('button', { name: 'Start another check', exact: true }).click()
  assert.equal(await page.getByRole('checkbox', { name: /permission to analyze this call/ }).isChecked(), false)
  checks.push('Another check resets consent and server results')
  const shortStart = frames.length
  await page.getByRole('checkbox', { name: /permission to analyze this call/ }).check()
  await start.click()
  await listening(page)
  await page.waitForFunction(() => document.querySelectorAll('.live-window-list li').length >= 1)
  await page.getByRole('button', { name: 'Stop', exact: true }).click()
  await page.getByText('Complete', { exact: true }).waitFor()
  await captureEnded(page)
  const shortFinal = frames.slice(shortStart).find((message) => message.type === 'final')
  assert.ok(shortFinal && shortFinal.type === 'final' && shortFinal.windows_kept > 0 && shortFinal.windows_kept < 3)
  assert.equal(shortFinal.running_result, null)
  assert.equal(await page.locator('.verdict-tag').count(), 0)
  checks.push('Short Stop below three kept windows produces no verdict')
  await page.getByRole('button', { name: 'Start another check', exact: true }).click()
  await page.getByRole('checkbox', { name: /permission to analyze this call/ }).focus()
  await page.keyboard.press('Space')
  await page.keyboard.press('Tab')
  assert.ok(await start.evaluate((element) => element === document.activeElement))
  await page.keyboard.press('Enter')
  await listening(page)
  await page.getByRole('link', { name: 'History', exact: true }).focus()
  await page.keyboard.press('Enter')
  await page.getByRole('heading', { name: 'History', level: 1, exact: true }).waitFor()
  await captureEnded(page)
  checks.push('Keyboard Start and route navigation release capture')
  await page.goto('/live')
  await page.getByRole('checkbox', { name: /permission to analyze this call/ }).check()
  await start.click()
  await listening(page)
  await page.evaluate(() => window.__liveAcceptance.sockets.at(-1)?.close())
  await page.getByRole('alert').waitFor()
  await captureEnded(page)
  assert.ok((await page.getByRole('alert').innerText()).includes('No final result'))
  checks.push('Interrupted socket displays no-final-result error and stops capture')
  assert.deepEqual(wireErrors, [])
  assert.deepEqual(consoleErrors, [])
  result.passed = true
  await context.close()
} catch (error) {
  result.passed = false
  result.error = String(error).replaceAll(password, '[redacted]')
  process.exitCode = 1
} finally {
  await browser?.close()
  await unlink(fixture)
  await rmdir(dirname(fixture))
  result.finished_utc = new Date().toISOString()
  await writeFile(join(out, 'verification.json'), JSON.stringify(result, null, 2) + '\n')
  console.log(JSON.stringify({ passed: result.passed, checks, error: result.error }))
}
