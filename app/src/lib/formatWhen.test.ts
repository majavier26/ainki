import { describe, expect, it } from 'vitest'
import { formatWhen } from './formatWhen'

// Wednesday 16 December 2026, 15:30 local time
const NOW = new Date(2026, 11, 16, 15, 30)

describe('formatWhen', () => {
  it('shows the time for today', () => {
    expect(formatWhen(new Date(2026, 11, 16, 9, 5), NOW, 'en-US')).toBe('9:05 AM')
  })

  it('shows the weekday for the last six days', () => {
    expect(formatWhen(new Date(2026, 11, 15, 23, 59), NOW, 'en-US')).toBe('Tue')
    expect(formatWhen(new Date(2026, 11, 10, 8, 0), NOW, 'en-US')).toBe('Thu')
  })

  it('shows the date from a week ago, with the year only when it differs', () => {
    expect(formatWhen(new Date(2026, 11, 9, 8, 0), NOW, 'en-US')).toBe('Dec 9')
    expect(formatWhen(new Date(2025, 11, 20, 8, 0), NOW, 'en-US')).toBe('Dec 20, 2025')
  })
})
