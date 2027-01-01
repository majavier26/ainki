import { describe, expect, it } from 'vitest'
import { gapLabel } from './review'

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

describe('gapLabel', () => {
  it.each([
    [30_000, '1m'],
    [10 * MINUTE, '10m'],
    [3 * HOUR, '3h'],
    [2 * DAY, '2d'],
    [60 * DAY, '2mo'],
    [730 * DAY, '2y'],
  ])('%i ms is %s', (ms, label) => {
    expect(gapLabel(ms)).toBe(label)
  })
})
