import type { MeRow } from '../api/schemas/me'
import type { UserLanguageRow } from '../api/schemas/language'

export const SPANISH_ID = '00000000-0000-4000-8000-0000000000e5'
export const TURKISH_ID = '00000000-0000-4000-8000-0000000000a7'

const spanishRow: UserLanguageRow = {
  id: SPANISH_ID,
  language_code: 'es',
  language_name: 'Spanish',
  level: 'A2',
  gloss_view: 'meaning',
  target_retention: 0.9,
  is_current: true,
}

const turkishRow: UserLanguageRow = {
  id: TURKISH_ID,
  language_code: 'tr',
  language_name: 'Turkish',
  level: 'A1',
  gloss_view: 'meaning',
  target_retention: 0.9,
  is_current: false,
}

export const userLanguageRows: UserLanguageRow[] = [spanishRow, turkishRow]

const asCurrent = (row: UserLanguageRow): NonNullable<MeRow['current_language']> => ({
  id: row.id,
  language_code: row.language_code,
  language_name: row.language_name,
  level: row.level,
  gloss_view: row.gloss_view,
  target_retention: row.target_retention,
})

export const meRow = (current: 'es' | 'tr' = 'es'): MeRow => ({
  id: '00000000-0000-4000-8000-000000000001',
  email: 'ian@example.com',
  display_name: 'Ian',
  timezone: 'Asia/Manila',
  gloss_language: 'en',
  current_language: asCurrent(current === 'es' ? spanishRow : turkishRow),
})
