export const CEFR_LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'] as const
export type Cefr = (typeof CEFR_LEVELS)[number]

export type GlossView = 'meaning' | 'word_by_word'

/** The language the learner is studying right now. Every screen filters by it. */
export type CurrentLanguage = {
  id: string
  code: string
  name: string
  level: Cefr
  glossView: GlossView
  targetRetention: number
}

export type Me = {
  id: string
  email: string
  displayName: string
  timezone: string
  glossLanguage: string
  currentLanguage: CurrentLanguage | null
}

export const isCefr = (value: string): value is Cefr =>
  (CEFR_LEVELS as readonly string[]).includes(value)
