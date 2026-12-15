import type { Cefr, GlossView } from './user'

export type Language = {
  code: string
  name: string
  latinScript: boolean
  direction: 'ltr' | 'rtl'
}

export type UserLanguage = {
  id: string
  code: string
  name: string
  level: Cefr
  glossView: GlossView
  targetRetention: number
  isCurrent: boolean
}
