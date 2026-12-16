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

export const messageSchema = z.strictObject({
  id: z.uuid(),
  role: messageRoleSchema,
  body: z.string(),
  created_at: z.iso.datetime({ offset: true }),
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
