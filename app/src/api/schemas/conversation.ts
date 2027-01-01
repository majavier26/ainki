import { z } from 'zod'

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

// A word met for the first time in a reply (S1-02 sends these once the reply is glossed)
export const newTermSchema = z.strictObject({
  lexeme: z.number().int(),
  sense: z.number().int(),
  sentence: z.uuid(),
  lemma: z.string(),
  hint: z.string().optional(),
  gloss: z.string(),
})

export const messageSchema = z.strictObject({
  id: z.uuid(),
  role: messageRoleSchema,
  body: z.string(),
  created_at: z.iso.datetime({ offset: true }),
  new_terms: z.array(newTermSchema).optional(),
})

export const threadSchema = z.strictObject({
  id: z.uuid(),
  title: z.string(),
  messages: z.array(messageSchema),
  // A reply is being written right now, maybe for a tab that has since closed
  replying: z.boolean(),
})

export type MessageRow = z.infer<typeof messageSchema>
export type ThreadRow = z.infer<typeof threadSchema>
