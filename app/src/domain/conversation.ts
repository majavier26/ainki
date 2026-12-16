export type MessageRole = 'learner' | 'partner'

/** The newest message in a chat, for its row in the list. */
export type LastMessage =
  { role: 'learner'; body: string; sentAt: Date } | { role: 'partner'; body: string; sentAt: Date }

export type ConversationSummary = {
  id: string
  title: string
  updatedAt: Date
  /** null for a new chat with no messages yet */
  lastMessage: LastMessage | null
}
