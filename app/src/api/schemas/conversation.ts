import { z } from 'zod'
import { sentenceRowSchema } from './sentence'

export const messageRoleSchema = z.enum(['learner', 'partner'])

export const lastMessageSchema = z.strictObject({
  role: messageRoleSchema,
  body: z.string(),
  created_at: z.iso.datetime({ offset: true }),
})

export const conversationSummarySchema = z.strictObject({
  id: z.uuid(),
  title: z.string(),
  updated_at: z.iso.datetime({ offset: true }),
  // Left out of a new chat that has no messages yet
  last_message: lastMessageSchema.optional(),
})

export type ConversationSummaryRow = z.infer<typeof conversationSummarySchema>

export const glossStatusSchema = z.enum(['pending', 'done', 'failed'])

// A word met for the first time in a reply (S1-02 sends these once the reply is glossed)
export const newTermSchema = z.strictObject({
  lexeme: z.number().int(),
  sense: z.number().int(),
  sentence: z.int(), // the first sentence it appears in
  lemma: z.string(),
  hint: z.string().optional(),
  gloss: z.string(),
})

export const messageSchema = z.strictObject({
  id: z.uuid(),
  role: messageRoleSchema,
  body: z.string(),
  created_at: z.iso.datetime({ offset: true }),
  // Partner messages only (S1-02); sentences and new_terms come once the reply is glossed
  gloss_status: glossStatusSchema.optional(),
  sentences: z.array(sentenceRowSchema).optional(),
  new_terms: z.array(newTermSchema).optional(),
})

// A meaning the thread's sentences point at, for the gloss bubble (S1-03)
export const senseSchema = z.strictObject({
  id: z.int(),
  lexeme_id: z.int(),
  lemma: z.string(),
  upos: z.string(),
  noun_class_hint: z.string().optional(),
  reading: z.string().optional(),
  literal: z.string().optional(),
  glosses: z.array(z.string()),
  // I have a live word note for this word and meaning (S1-05)
  saved: z.boolean(),
})

export const threadSchema = z.strictObject({
  id: z.uuid(),
  title: z.string(),
  messages: z.array(messageSchema),
  senses: z.array(senseSchema),
  // A reply is being written right now, maybe for a tab that has since closed
  replying: z.boolean(),
})

export type MessageRow = z.infer<typeof messageSchema>
export type SenseRow = z.infer<typeof senseSchema>
export type ThreadRow = z.infer<typeof threadSchema>
