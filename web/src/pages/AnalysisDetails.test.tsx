import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { StrictMode } from 'react'
import { createMemoryRouter } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { markSignedIn } from '../session/session'
import AnalysisDetails from './AnalysisDetails'

const id = `req_${'a'.repeat(32)}`
const analysis = { request_id: id, prediction: 'uncertain', confidence: 0.99, risk_level: 'MEDIUM', model_version: 'mock', profile_version: 'profile', policy_version: 'risk', notice: 'Decision support only.', spoof_probability: null, threshold: null, uncertain_band: null, policy_provenance: null, windows: null }
const stored = { analysis, note: null, created_at: '2026-12-05T10:00:00Z' }
const fetchMock = vi.fn<typeof fetch>()
const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status })
function show(strict = false) {
  const router = createMemoryRouter([{ path: '/history/:requestId', element: <AnalysisDetails /> }, { path: '/history', element: <h1>History</h1> }], { initialEntries: [{ pathname: `/history/${id}`, state: { returnTo: '/history?note=missing&page=2' } }] })
  const app = <RouterProvider router={router} />
  render(strict ? <StrictMode>{app}</StrictMode> : app)
  return router
}
beforeEach(() => { markSignedIn('analyst01'); fetchMock.mockReset(); vi.stubGlobal('fetch', fetchMock) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

describe('saved result', () => {
  it('loads the actual request ID once in StrictMode and displays unavailable legacy evidence', async () => {
    fetchMock.mockResolvedValueOnce(json(200, stored)); show(true)
    await screen.findByRole('heading', { name: 'Cannot decide' })
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0]?.[0]).toBe(`/api/analyses/${id}`)
    expect(screen.getByText('Exact score not available')).toBeTruthy()
    expect(screen.getByRole('textbox', { name: 'Review note' })).toBeTruthy()
  })
  it('shows an unknown request separately from service failure', async () => {
    fetchMock.mockResolvedValueOnce(json(404, { error: { code: 'not_found', message: 'Missing', request_id: null } })); show()
    await screen.findByRole('heading', { name: 'Result not found' })
    expect(screen.queryByRole('textbox')).toBeNull()
  })
  it('retries a network failure', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('offline')).mockResolvedValueOnce(json(200, stored)); show()
    await screen.findByRole('alert')
    await userEvent.click(screen.getByRole('button', { name: 'Retry' }))
    await screen.findByRole('heading', { name: 'Cannot decide' })
  })
  it('returns to the exact History filter and page', async () => {
    fetchMock.mockResolvedValueOnce(json(200, stored)); const router = show()
    await screen.findByRole('heading', { name: 'Cannot decide' })
    await userEvent.click(screen.getByRole('link', { name: 'Back to History' }))
    expect(router.state.location.search).toBe('?note=missing&page=2')
  })
  it('never shows the previous result while another request is loading', async () => {
    fetchMock.mockResolvedValueOnce(json(200, stored)); const router = show()
    await screen.findByRole('heading', { name: 'Cannot decide' })
    fetchMock.mockReturnValueOnce(new Promise(() => undefined))
    await act(() => router.navigate(`/history/req_${'b'.repeat(32)}`))
    expect(screen.queryByRole('heading', { name: 'Cannot decide' })).toBeNull()
    expect(screen.getByRole('status').textContent).toContain('Loading')
  })
})
