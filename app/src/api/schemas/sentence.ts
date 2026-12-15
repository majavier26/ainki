import { z } from 'zod'

// Mirrors api/app/gloss/contract.py exactly: snake_case keys, strict objects. The API leaves
// out empty optionals (exclude_none) rather than sending null, so they are .optional(), never
// .nullable().

const feats = z.record(z.string(), z.string())

export const morphSchema = z.strictObject({
  form: z.string(),
  gloss: z.string(),
  lexeme: z.int().optional(),
  slot: z.int().optional(),
})

export const wordSchema = z.strictObject({
  start: z.int().nonnegative(), // UTF-16 units, like JavaScript's text.slice()
  end: z.int(),
  gloss: z.string(),
  lexeme: z.int().optional(),
  sense: z.int().optional(),
  reading: z.string().optional(),
  feats,
  morphs: z.array(morphSchema).optional(),
})

export const segmentSchema = z.strictObject({
  id: z.string().regex(/^s\d+$/),
  gloss: z.string(),
  lexeme: z.int().optional(), // set only when the group is an idiom or expression
  sense: z.int().optional(),
  feats,
  words: z.array(wordSchema).min(1),
})

export const sentenceRowSchema = z.strictObject({
  id: z.int(),
  language_code: z.string(),
  text: z.string(),
  translation: z.string().optional(),
  segments: z.array(segmentSchema),
  position: z.int().nonnegative(),
})

export type MorphRow = z.infer<typeof morphSchema>
export type WordRow = z.infer<typeof wordSchema>
export type SegmentRow = z.infer<typeof segmentSchema>
export type SentenceRow = z.infer<typeof sentenceRowSchema>
