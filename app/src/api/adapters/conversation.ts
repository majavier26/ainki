import type { ConversationSummary, LastMessage, Message, Thread } from '../../domain/conversation'
import type { ConversationSummaryRow, MessageRow, ThreadRow } from '../schemas/conversation'

const toLastMessage = (row: NonNullable<ConversationSummaryRow['last_message']>): LastMessage => ({
  role: row.role,
  body: row.body,
  sentAt: new Date(row.created_at),
})

export const toConversationSummary = (row: ConversationSummaryRow): ConversationSummary => ({
  id: row.id,
  title: row.title,
  updatedAt: new Date(row.updated_at),
  lastMessage: row.last_message ? toLastMessage(row.last_message) : null,
})

export const toMessage = (row: MessageRow): Message => ({
  id: row.id,
  role: row.role,
  body: row.body,
  sentAt: new Date(row.created_at),
})

export const toThread = (row: ThreadRow): Thread => ({
  id: row.id,
  title: row.title,
  messages: row.messages.map((message): Message => toMessage(message)),
  replying: row.replying,
})
