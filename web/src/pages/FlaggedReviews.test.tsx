import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { HistoryResponse } from '../api/types'
import { loadHistoryPage } from '../history/history'
import FlaggedReviews from './FlaggedReviews'

vi.mock('../history/history', () => ({ loadHistoryPage: vi.fn() }))

const id = `req_${'a'.repeat(32)}` as `req_${string}`
const record: HistoryResponse['items'][number] = {
  analysis: { request_id: id, prediction: 'uncertain', confidence: 0.5, risk_level: 'MEDIUM', model_version: 'cnn-v2', profile_version: 'preprocessing-v1', policy_version: 'risk-v2', notice: 'Decision support only.' },
  created_at: '2026-12-01T09:00:00Z', note: null,
}
const body: HistoryResponse = { items: [record], total: 1, page: 1, page_size: 10, counts: { synthetic: 0, uncertain: 1, authentic: 0 } }

function show(url = '/reviews') {
  const router = createMemoryRouter([
    { path: '/reviews', element: <FlaggedReviews /> },
    { path: '/history/:requestId', element: <h1>Analysis details</h1> },
  ], { initialEntries: [url] })
  render(<RouterProvider router={router} />)
  return router
}

beforeEach(() => { vi.mocked(loadHistoryPage).mockReset().mockResolvedValue(body) })
afterEach(cleanup)

describe('Flagged reviews', () => {
  it('loads pending synthetic and uncertain results and preserves the return URL', async () => {
    const router = show('/reviews?q=req_abc&page=2')
    await screen.findByRole('heading', { name: id })
    expect(loadHistoryPage).toHaveBeenCalledWith(expect.objectContaining({ verdict: ['synthetic', 'uncertain'], note: 'missing', q: 'req_abc', page: 2 }))
    await userEvent.click(screen.getByRole('link', { name: `Review result ${id}` }))
    expect(router.state.location.pathname).toBe(`/history/${id}`)
    expect(router.state.location.state).toEqual({ returnTo: '/reviews?q=req_abc&page=2' })
  })

  it('switches to reviewed with a new API filter and has an honest empty state', async () => {
    vi.mocked(loadHistoryPage).mockResolvedValue({ ...body, items: [], total: 0 })
    const router = show()
    await screen.findByRole('heading', { name: 'No pending reviews' })
    await userEvent.click(screen.getByRole('link', { name: 'Reviewed' }))
    await screen.findByRole('heading', { name: 'No reviewed results' })
    expect(router.state.location.search).toBe('?status=reviewed')
    await waitFor(() => expect(loadHistoryPage).toHaveBeenLastCalledWith(expect.objectContaining({ verdict: ['synthetic', 'uncertain'], note: 'present' })))
  })

  it('rejects an inverted date range before making a request', async () => {
    show()
    await screen.findByRole('heading', { name: id })
    fireEvent.change(screen.getByLabelText('From (UTC)'), { target: { value: '2026-12-03' } })
    fireEvent.change(screen.getByLabelText('To (UTC)'), { target: { value: '2026-12-01' } })
    await userEvent.click(screen.getByRole('button', { name: 'Apply filters' }))
    expect(screen.getByRole('alert').textContent).toBe('From must be on or before To.')
    expect(loadHistoryPage).toHaveBeenCalledTimes(1)
  })

  it('keeps keyboard focus through Apply and Clear, and restores fields on Back', async () => {
    const user = userEvent.setup()
    const router = show()
    await screen.findByRole('heading', { name: id })
    await user.type(screen.getByRole('textbox', { name: 'Search request ID' }), 'req_a')
    const apply = screen.getByRole('button', { name: 'Apply filters' })
    await user.click(apply)
    await waitFor(() => expect(router.state.location.search).toBe('?q=req_a'))
    expect(document.activeElement).toBe(apply)
    expect((screen.getByRole('textbox', { name: 'Search request ID' }) as HTMLInputElement).value).toBe('req_a')

    const clear = screen.getByRole('link', { name: 'Clear filters' })
    await user.click(clear)
    await waitFor(() => expect(router.state.location.search).toBe(''))
    expect(document.activeElement).toBe(clear)
    await waitFor(() => expect((screen.getByRole('textbox', { name: 'Search request ID' }) as HTMLInputElement).value).toBe(''))

    await router.navigate(-1)
    await waitFor(() => expect(router.state.location.search).toBe('?q=req_a'))
    await waitFor(() => expect((screen.getByRole('textbox', { name: 'Search request ID' }) as HTMLInputElement).value).toBe('req_a'))
  })
})
