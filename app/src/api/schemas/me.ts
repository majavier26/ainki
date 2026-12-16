import { z } from 'zod'

export const cefrSchema = z.enum(['A1', 'A2', 'B1', 'B2', 'C1', 'C2'])
export const glossViewSchema = z.enum(['meaning', 'word_by_word'])

export const currentLanguageSchema = z.strictObject({
  id: z.uuid(),
  language_code: z.string(),
  language_name: z.string(),
  level: cefrSchema,
  gloss_view: glossViewSchema,
  target_retention: z.number(),
})

export const meSchema = z.strictObject({
  id: z.uuid(),
  email: z.string(),
  display_name: z.string(),
  timezone: z.string(),
  gloss_language: z.string(),
  // Left out until a language is picked
  current_language: currentLanguageSchema.optional(),
})

export type CurrentLanguageRow = z.infer<typeof currentLanguageSchema>
export type MeRow = z.infer<typeof meSchema>
