import { expect, it } from 'vitest'
import { utcOffsetLabel } from './utcOffset'

it.each([
  ['GMT', 'UTC+00:00'], ['GMT+1', 'UTC+01:00'], ['GMT+01:00', 'UTC+01:00'],
  ['GMT-03:30', 'UTC-03:30'], ['GMT+05:45', 'UTC+05:45'],
])('formats %s as %s', (input, expected) => {
  expect(utcOffsetLabel(input)).toBe(expected)
})
