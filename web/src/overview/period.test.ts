import { describe, expect, it, vi } from 'vitest'

// A zone behind UTC, set before the formatter is built: there a UTC midnight is the evening before, so any slip into
// local time moves a date by a day and fails here, while CI runs in UTC and would not notice. It also has a summer-time
// change (8 Mar 2026), crossed below.
vi.hoisted(() => {
  vi.stubEnv('TZ', 'America/Los_Angeles')
})

const { addDays, dayCount, formatPeriod, isIsoDay, previousPeriod } = await import('./period')

it('really runs in America/Los_Angeles (UTC-8 in December)', () => {
  expect(new Date('2026-12-05T00:00:00Z').getTimezoneOffset()).toBe(480)
})

describe('isIsoDay', () => {
  it.each(['2026-12-05', '2024-02-29', '0001-01-01', '9999-12-31', '0050-06-15'])('accepts %s', (value) => {
    expect(isIsoDay(value)).toBe(true)
  })

  it.each([
    '2026-02-29', // not a leap year
    '2026-13-01',
    '2026-12-32',
    '2026-12-5',
    '2026-12-05T00:00:00Z',
    ' 2026-12-05',
    '+02026-12-05',
    '',
  ])('refuses %j', (value) => {
    expect(isIsoDay(value)).toBe(false)
  })

  it.each([null, undefined, 20261205, new Date(0)])('refuses a non-string %j', (value) => {
    expect(isIsoDay(value)).toBe(false)
  })
})

describe('addDays', () => {
  it.each([
    ['2026-12-05', 1, '2026-12-06'],
    ['2026-12-31', 1, '2027-01-01'],
    ['2026-03-01', -1, '2026-02-28'],
    ['2024-03-01', -1, '2024-02-29'],
    ['2026-11-29', -7, '2026-11-22'],
    ['2026-03-07', 2, '2026-03-09'], // across the local summer-time change: days, not 24-hour steps in local time
    ['0050-01-01', -1, '0049-12-31'], // years under 100 stay as they are (Date.UTC would give 1949)
    ['0001-01-01', -1, '0000-12-31'],
  ])('%s %+d → %s', (iso, days, expected) => {
    expect(addDays(iso, days)).toBe(expected)
  })

  it('is null outside 0000-9999 and for a non-date', () => {
    expect(addDays('0000-01-01', -1)).toBeNull()
    expect(addDays('9999-12-31', 1)).toBeNull()
    expect(addDays('2026-02-30', 1)).toBeNull()
  })
})

describe('dayCount', () => {
  it.each([
    ['2026-12-05', '2026-12-05', 1],
    ['2026-11-29', '2026-12-05', 7],
    ['2026-02-22', '2026-03-07', 14],
    ['2025-12-06', '2026-12-05', 365],
    ['2026-03-05', '2026-03-12', 8], // the local summer-time change in between
  ])('%s..%s → %d', (from, to, expected) => {
    expect(dayCount(from, to)).toBe(expected)
  })

  it('is null when to is before from, or a date is not real', () => {
    expect(dayCount('2026-12-05', '2026-12-04')).toBeNull()
    expect(dayCount('2026-02-30', '2026-03-01')).toBeNull()
  })
})

describe('previousPeriod', () => {
  it('the agreed case: the 7 days just before the current 7', () => {
    expect(previousPeriod({ from: '2026-11-29', to: '2026-12-05' })).toEqual({ from: '2026-11-22', to: '2026-11-28' })
  })

  it.each([
    [{ from: '2026-12-05', to: '2026-12-05' }, { from: '2026-12-04', to: '2026-12-04' }],
    [{ from: '2026-01-01', to: '2026-01-07' }, { from: '2025-12-25', to: '2025-12-31' }],
    [{ from: '2024-03-01', to: '2024-03-07' }, { from: '2024-02-23', to: '2024-02-29' }],
  ])('same length, ending the day before: %j', (period, expected) => {
    const previous = previousPeriod(period)
    expect(previous).toEqual(expected)
    expect(dayCount(previous!.from, previous!.to)).toBe(dayCount(period.from, period.to))
    expect(addDays(previous!.to, 1)).toBe(period.from)
  })

  it('is null for a period that is not one, or one that would start before 0000-01-01', () => {
    expect(previousPeriod({ from: '2026-12-05', to: '2026-11-29' })).toBeNull()
    expect(previousPeriod({ from: 'today', to: '2026-12-05' })).toBeNull()
    expect(previousPeriod({ from: '0000-01-03', to: '0000-01-09' })).toBeNull()
  })
})

describe('formatPeriod', () => {
  it.each([
    [{ from: '2026-11-29', to: '2026-12-05' }, '29 Nov – 5 Dec 2026'],
    [{ from: '2026-11-22', to: '2026-11-28' }, '22 Nov – 28 Nov 2026'],
    [{ from: '2025-12-29', to: '2026-01-04' }, '29 Dec 2025 – 4 Jan 2026'],
    [{ from: '2026-12-05', to: '2026-12-05' }, '5 Dec 2026'],
  ])('%j → %s, in UTC days whatever the browser zone', (period, expected) => {
    expect(formatPeriod(period)).toBe(expected)
  })
})
