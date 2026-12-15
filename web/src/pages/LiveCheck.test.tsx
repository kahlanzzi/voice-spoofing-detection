import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { LiveSessionView } from '../live/useLiveSession'
import LiveCheck from './LiveCheck'

const live = vi.hoisted(() => ({
  view: {} as LiveSessionView,
  start: vi.fn(),
  stop: vi.fn(),
  reset: vi.fn(),
}))

vi.mock('../live/useLiveSession', () => ({ useLiveSession: () => live }))

beforeEach(() => {
  live.view = { phase: 'idle', message: '', ready: null, windows: [], runningResult: null, trend: null }
  live.start.mockReset()
  live.stop.mockReset()
  live.reset.mockReset()
})
afterEach(cleanup)

describe('Live Check page', () => {
  it('requires explicit consent before requesting microphone access', async () => {
    render(<LiveCheck />)
    const start = screen.getByRole('button', { name: 'Start live check' })
    expect(start.hasAttribute('disabled')).toBe(true)
    expect(screen.getByText(/other party’s consent may be legally required/i)).toBeTruthy()
    await userEvent.click(screen.getByRole('checkbox', { name: /permission to analyze this call’s audio/i }))
    expect(start.hasAttribute('disabled')).toBe(false)
    await userEvent.click(start)
    expect(live.start).toHaveBeenCalledOnce()
  })

  it('shows only the server verdict and the ordered server window labels', async () => {
    live.view = {
      phase: 'listening',
      message: 'Microphone is active.',
      ready: { type: 'ready', session_id: `live_${'a'.repeat(32)}`, window_s: 2, warmup_kept_windows: 3, max_message_bytes: 65536, idle_timeout_s: 30, max_session_s: 600, is_mock: false },
      windows: [
        { index: 0, start_s: 0, end_s: 2, p: null, label: 'no_speech' },
        { index: 1, start_s: 2, end_s: 4, p: 0.2, label: 'authentic' },
      ],
      runningResult: { spoof_probability: 0.2, prediction: 'authentic', confidence: 0.8, risk_level: 'LOW' },
      trend: 0.2,
    }
    render(<LiveCheck />)
    expect(screen.getByText('Listening')).toBeTruthy()
    expect(screen.getAllByText('Likely authentic')).toHaveLength(2)
    expect(screen.getByText('No speech')).toBeTruthy()
    expect(screen.getByText('1 of 3 kept windows received.')).toBeTruthy()
    const list = screen.getByRole('list')
    expect(within(list).getAllByRole('listitem')).toHaveLength(2)
    expect(screen.getByText(/Spoof probability/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Stop' })).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
    expect(live.stop).toHaveBeenCalledOnce()
  })

  it('does not display a verdict when the server returns none', () => {
    live.view = { phase: 'complete', message: 'More speech was needed.', ready: null, windows: [], runningResult: null, trend: null }
    render(<LiveCheck />)
    expect(screen.getByText('More speech was needed. No verdict is available.')).toBeTruthy()
    expect(screen.queryByText('Synthetic')).toBeNull()
    expect(screen.getByRole('button', { name: 'Start another check' })).toBeTruthy()
  })
})


it.each([
  ['authentic', 'Likely authentic', 'LOW'],
  ['uncertain', 'Cannot decide', 'MEDIUM'],
  ['synthetic', 'Likely synthetic', 'HIGH'],
] as const)('uses shared D67 wording and an icon for %s server labels', (prediction, label, risk) => {
  live.view = {
    phase: 'complete', message: 'Complete', ready: null, trend: null,
    windows: [{ index: 0, start_s: 0, end_s: 2, p: .5, label: prediction }],
    runningResult: { spoof_probability: .5, confidence: .5, prediction, risk_level: risk },
  }
  render(<LiveCheck />)
  const labels = screen.getAllByText(label)
  expect(labels).toHaveLength(2)
  for (const element of labels) {
    const badge = element.closest('.verdict-tag, .live-window-label')
    expect(badge?.querySelector('svg[aria-hidden="true"]')).toBeTruthy()
  }
  expect(screen.queryByText(/^(Authentic|Synthetic|Uncertain)$/)).toBeNull()
})
