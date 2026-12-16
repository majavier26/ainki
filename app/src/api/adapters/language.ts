import type { Language, UserLanguage } from '../../domain/language'
import type { LanguageRow, UserLanguageRow } from '../schemas/language'

export const toLanguage = (row: LanguageRow): Language => ({
  code: row.code,
  name: row.name,
  latinScript: row.latin_script,
  direction: row.direction,
})

export const toUserLanguage = (row: UserLanguageRow): UserLanguage => ({
  id: row.id,
  code: row.language_code,
  name: row.language_name,
  level: row.level,
  glossView: row.gloss_view,
  targetRetention: row.target_retention,
  isCurrent: row.is_current,
})
