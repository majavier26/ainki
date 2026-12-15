export type Streak = {
  streak: number
  xp: number
}

// TODO(S5-03): read the streak and XP from the API
export const useStreak = (): Streak => ({ streak: 0, xp: 0 })
