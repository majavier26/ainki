import { describe, expect, it } from 'vitest'
import { activityCells } from './activity'

// Wednesday 6 January 2027, midday
const TODAY = new Date(2027, 0, 6, 12)

describe('activityCells', () => {
  it('covers 12 weeks from a Monday, ending with this week, with no level for later days', () => {
    const cells = activityCells({}, TODAY)

    expect(cells).toHaveLength(84)
    expect(cells[0]?.date).toBe('2026-10-19') // a Monday, 11 weeks before this Monday
    expect(cells.at(-1)?.date).toBe('2027-01-10') // this Sunday
    expect(cells.find((c) => c.date === '2027-01-06')?.level).toBe(0)
    expect(cells.find((c) => c.date === '2027-01-07')?.level).toBeNull()
  })

  it('shades by how much practice a day had', () => {
    const cells = activityCells(
      { '2027-01-01': 3, '2027-01-02': 10, '2027-01-03': 20, '2027-01-04': 40 },
      TODAY,
    )
    const level = (date: string) => cells.find((c) => c.date === date)?.level

    expect([
      level('2027-01-01'),
      level('2027-01-02'),
      level('2027-01-03'),
      level('2027-01-04'),
    ]).toEqual([1, 2, 3, 4])
  })
})
