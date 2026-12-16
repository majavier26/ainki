import type { CurrentLanguage, Me } from '../../domain/user'
import type { CurrentLanguageRow, MeRow } from '../schemas/me'

const toCurrentLanguage = (row: CurrentLanguageRow): CurrentLanguage => ({
  id: row.id,
  code: row.language_code,
  name: row.language_name,
  level: row.level,
  glossView: row.gloss_view,
  targetRetention: row.target_retention,
})

export const toMe = (row: MeRow): Me => ({
  id: row.id,
  email: row.email,
  displayName: row.display_name,
  timezone: row.timezone,
  glossLanguage: row.gloss_language,
  currentLanguage: row.current_language ? toCurrentLanguage(row.current_language) : null,
})
