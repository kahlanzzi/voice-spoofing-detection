import { cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import type { DisplayAnalysis } from '../api/types'
import ResultCard from './ResultCard'
import { boardPosition } from './decisionScale'

afterEach(cleanup)
const real: DisplayAnalysis = { request_id: `req_${'e'.repeat(32)}`, prediction: 'uncertain', confidence: 0.99,
  risk_level: 'MEDIUM', model_version: 'test-model', profile_version: 'test-profile', policy_version: 'test-policy',
  notice: 'Test fixture only. Decision support.', spoof_probability: 0.9900001, threshold: 0.63349,
  uncertain_band: [0.26999, 0.99699], windows: [
    { index: 0, start_s: 0, end_s: 2, p: null, label: 'no_speech' },
    { index: 1, start_s: 2, end_s: 4, p: 0.9900001, label: 'uncertain' },
  ] }

describe('Enterprise result evidence', () => {
  it('shows all major policy labels and explicitly names the nonlinear scale', () => {
    render(<ResultCard analysis={real} />)
    for (const number of ['0.270', '0.633', '0.997']) expect(screen.getByText(number)).toBeTruthy()
    expect(screen.getByRole('img', { name: /Nonlinear scale/ }).getAttribute('aria-label')).toContain('0.9900001')
    expect(screen.getByText(/Nonlinear scale ·/)).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Cannot decide' })).toBeTruthy()
  })
  it('displays server window labels and keeps no-speech visible without p', () => {
    render(<ResultCard analysis={real} />)
    const windows = screen.getByRole('region', { name: 'Audio windows' })
    expect(within(windows).getByText('No speech')).toBeTruthy()
    expect(within(windows).getByText('Not scored')).toBeTruthy()
    expect(within(windows).getByText('Cannot decide')).toBeTruthy()
    expect(within(windows).getAllByRole('listitem')).toHaveLength(2)
  })
  it('uses returned bounds for later policies instead of risk-v1 constants', () => {
    render(<ResultCard analysis={{ ...real, threshold: 0.5, uncertain_band: [0.2, 0.8] }} />)
    expect(screen.getByText('0.200')).toBeTruthy()
    expect(screen.queryByText('0.270')).toBeNull()
  })
  it('shows score unavailable and no timeline for null/legacy results', () => {
    render(<ResultCard analysis={{ ...real, spoof_probability: null, threshold: null, uncertain_band: null, windows: null }} />)
    expect(screen.getByText('Exact score not available')).toBeTruthy()
    expect(screen.queryByRole('region', { name: 'Audio windows' })).toBeNull()
    expect(screen.queryByRole('img')).toBeNull()
  })
  it('keeps confidence in collapsed technical details, not the decision board', () => {
    render(<ResultCard analysis={real} fileName="private-caller.wav" />)
    expect(document.querySelector('details')?.open).toBe(false)
    expect(document.querySelector('.score-val')?.closest('details')).toBeTruthy()
    expect(document.body.textContent).not.toContain('private-caller.wav')
  })
})

describe('nonlinear plot coordinates', () => {
  it.each([[0, 0], [0.27, 25], [0.633, 50], [0.997, 75], [1, 100]])('places %s at %s', (p, x) => {
    expect(boardPosition(p, 0.27, 0.633, 0.997)).toBeCloseTo(x)
  })
  it('handles bounds at zero/one and a zero-width band without NaN', () => {
    for (const p of [0, 0.5, 1]) expect(Number.isFinite(boardPosition(p, 0, 0, 1))).toBe(true)
    expect(Number.isFinite(boardPosition(0.5, 0.5, 0.5, 0.5))).toBe(true)
  })
})
