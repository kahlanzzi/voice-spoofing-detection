// WebSocket /api/live through nginx in a real browser (L1; docs/api_design.md §4.9). The page opens the socket
// itself, so the browser sends its own Origin and the vsd_session cookie (Path=/api), and its CSP applies to the
// connection: default-src 'self' must allow the same-origin ws:// URL, with no "Content Security Policy" console
// message. The stack runs the MockAnalyzer, so start is refused (L1-R2): one error, analysis_unavailable with
// retry_after_s, then close 1013. No sign-in POST: e2e-main's session from the setup project.
import { expect, test } from './support/fixtures.ts'

type LiveOutcome = { messages: unknown[]; code: number }

test('/api/live: start under the mock analyzer is refused with analysis_unavailable and close 1013', async ({ signedInPage: page }) => {
  const logs: string[] = []
  page.on('console', (message) => logs.push(message.text()))
  await page.goto('/analyze')

  const outcome = await page.evaluate(
    () =>
      new Promise<LiveOutcome>((resolve) => {
        const url = `${location.origin.replace(/^http/, 'ws')}/api/live`
        const socket = new WebSocket(url)
        const messages: unknown[] = []
        socket.onopen = () => socket.send(JSON.stringify({ type: 'start', sample_rate: 48000, format: 'pcm_s16le' }))
        socket.onmessage = (event) => messages.push(JSON.parse(String(event.data)))
        socket.onclose = (event) => resolve({ messages, code: event.code }) // bounded by the test timeout
      }),
  )

  expect(outcome.code).toBe(1013)
  expect(outcome.messages).toEqual([
    {
      type: 'error',
      error: { code: 'analysis_unavailable', message: expect.any(String), request_id: null },
      session_id: null,
      retry_after_s: expect.any(Number),
    },
  ])
  expect(logs.filter((text) => text.includes('Content Security Policy'))).toEqual([])
})
