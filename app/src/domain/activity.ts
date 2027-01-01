/** How much practice a day had, for one square: 0 is none, 4 is a lot. Future days are null. */
export type ActivityLevel = 0 | 1 | 2 | 3 | 4

export type ActivityCell = { date: string; count: number; level: ActivityLevel | null }

/** Practice events per local day, keyed YYYY-MM-DD */
export type DayCounts = Readonly<Record<string, number>>

export const ACTIVITY_WEEKS = 12

const dayKey = (d: Date): string =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

const levelOf = (count: number): ActivityLevel =>
  count === 0 ? 0 : count < 5 ? 1 : count < 15 ? 2 : count < 30 ? 3 : 4

/**
 * The last 12 weeks as 84 squares, a column per week from Monday, ending with this week. Days
 * after today have no level.
 */
export const activityCells = (days: DayCounts, today: Date): ActivityCell[] => {
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  const sinceMonday = (start.getDay() + 6) % 7
  start.setDate(start.getDate() - sinceMonday - (ACTIVITY_WEEKS - 1) * 7)
  return Array.from({ length: ACTIVITY_WEEKS * 7 }, (_, i): ActivityCell => {
    const d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i)
    const date = dayKey(d)
    const count = days[date] ?? 0
    return { date, count, level: d > today ? null : levelOf(count) }
  })
}
