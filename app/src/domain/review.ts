/** How many cards are up now: due reviews plus today's new cards. */
export type ReviewSummary = {
  due: number
  new: number
  total: number
  /** When the next scheduled card comes due, if any */
  nextDueAt: Date | null
}

/** How a review was asked (S2-01's exercise_type). inflect drills a form skill (S2-04). */
export type ExerciseType =
  | 'flashcard'
  | 'choose'
  | 'choose_reverse'
  | 'match'
  | 'build_to_english'
  | 'build_to_target'
  | 'fill_blank'
  | 'type_answer'
  | 'inflect'

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

/** A wait as the prototype says it: 5m, 3h, 2d, 4mo, 1.5y. */
export const gapLabel = (ms: number): string => {
  if (ms < HOUR) return `${Math.max(1, Math.round(ms / MINUTE))}m`
  const days = Math.round(ms / DAY)
  if (days < 1) return `${Math.round(ms / HOUR)}h`
  if (days < 30) return `${days}d`
  if (days < 365) return `${Math.round(days / 30)}mo`
  return `${Math.round(days / 36.5) / 10}y`
}
