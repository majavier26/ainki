import { z } from 'zod'
import { cefrSchema, glossViewSchema } from './me'

export const languageSchema = z.strictObject({
  code: z.string(),
  name: z.string(),
  latin_script: z.boolean(),
  direction: z.enum(['ltr', 'rtl']),
})

export const userLanguageSchema = z.strictObject({
  id: z.uuid(),
  language_code: z.string(),
  language_name: z.string(),
  level: cefrSchema,
  gloss_view: glossViewSchema,
  target_retention: z.number(),
  is_current: z.boolean(),
})

export type LanguageRow = z.infer<typeof languageSchema>
export type UserLanguageRow = z.infer<typeof userLanguageSchema>
