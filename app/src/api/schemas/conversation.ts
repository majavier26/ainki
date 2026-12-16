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
