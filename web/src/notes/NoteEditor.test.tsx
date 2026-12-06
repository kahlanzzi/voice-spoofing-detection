import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setSessionExpiredHandler } from '../api/client'
import { expire, markSignedIn } from '../session/session'
import NoteEditor from './NoteEditor'
import { confirmLeaveNotes, hasUnsavedNotes } from './unsaved'

const id = `req_${'a'.repeat(32)}` as const
const saved = { text: 'Called back.', updated_at: '2026-12-05T10:00:00Z', updated_by: 'analyst01' }
const fetchMock = vi.fn<typeof fetch>()
const response = (note: unknown) => new Response(JSON.stringify({ note }), { status: 200 })
function show(note: typeof saved | null = null) {
  const router = createMemoryRouter([{ path: '/edit', element: <NoteEditor requestId={id} note={note} /> }, { path: '/other', element: <h1>Other</h1> }], { initialEntries: ['/edit'] })
  render(<RouterProvider router={router} />)
  return router
}
const edit = (text: string) => fireEvent.change(screen.getByRole('textbox', { name: 'Review note' }), { target: { value: text } })
beforeEach(() => { markSignedIn('analyst01'); setSessionExpiredHandler(expire); fetchMock.mockReset(); vi.stubGlobal('fetch', fetchMock) })
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); expect(hasUnsavedNotes()).toBe(false) })

describe('analyst note lifecycle', () => {
  it('loads existing text without a write and disables saving an unchanged draft', () => {
    show(saved)
    expect(screen.getByRole<HTMLTextAreaElement>('textbox').value).toBe(saved.text)
    expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Save note' }).disabled).toBe(true)
    expect(fetchMock).not.toHaveBeenCalled()
  })
  it('saves through PUT once and uses the returned text and author', async () => {
    fetchMock.mockResolvedValue(response(saved)); show(); edit('  Called back.  ')
    await userEvent.click(screen.getByRole('button', { name: 'Save note' }))
    await screen.findByText('Note saved.')
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0]?.[0]).toBe(`/api/analyses/${id}/note`)
    expect(fetchMock.mock.calls[0]?.[1]).toMatchObject({ method: 'PUT', credentials: 'same-origin', body: JSON.stringify({ text: '  Called back.  ' }) })
    expect(screen.getByRole<HTMLTextAreaElement>('textbox').value).toBe(saved.text)
    expect(hasUnsavedNotes()).toBe(false)
  })
  it('removes an existing note by saving empty text', async () => {
    fetchMock.mockResolvedValue(response(null)); show(saved); edit('')
    await userEvent.click(screen.getByRole('button', { name: 'Save note' }))
    await screen.findByText('Note removed.')
    expect(fetchMock.mock.calls[0]?.[1]?.body).toBe(JSON.stringify({ text: '' }))
  })
  it('preserves the draft on failure and supports retry', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('offline')).mockResolvedValueOnce(response(saved))
    show(); edit(saved.text)
    await userEvent.click(screen.getByRole('button', { name: 'Save note' }))
    await screen.findByRole('alert')
    expect(screen.getByRole<HTMLTextAreaElement>('textbox').value).toBe(saved.text)
    await userEvent.click(screen.getByRole('button', { name: 'Save note' }))
    await screen.findByText('Note saved.')
  })
  it('discards a local edit without sending a request', async () => {
    show(saved); edit('Unfinished')
    await userEvent.click(screen.getByRole('button', { name: 'Discard changes' }))
    expect(screen.getByRole<HTMLTextAreaElement>('textbox').value).toBe(saved.text)
    expect(fetchMock).not.toHaveBeenCalled()
    expect(hasUnsavedNotes()).toBe(false)
  })
  it('keeps the route and draft when leaving is cancelled', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    const router = show(); edit('Unfinished')
    await act(() => router.navigate('/other'))
    expect(router.state.location.pathname).toBe('/edit')
    expect(screen.getByRole<HTMLTextAreaElement>('textbox').value).toBe('Unfinished')
  })
  it('allows confirmed navigation and removes the dirty flag', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const router = show(); edit('Unfinished')
    await act(() => router.navigate('/other'))
    await screen.findByRole('heading', { name: 'Other' })
    expect(hasUnsavedNotes()).toBe(false)
  })
  it('guards actions which clear the editor before navigation', () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    show(); edit('Unfinished')
    expect(confirmLeaveNotes()).toBe(false)
    expect(hasUnsavedNotes()).toBe(true)
  })
  it('does not block the authentication guard after expiry', async () => {
    const confirm = vi.spyOn(window, 'confirm')
    const router = show(); edit('Unfinished'); act(() => expire())
    await act(() => router.navigate('/other'))
    await waitFor(() => expect(router.state.location.pathname).toBe('/other'))
    expect(confirm).not.toHaveBeenCalled()
  })
})
