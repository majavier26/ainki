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

export type Message = {
  id: string
  role: MessageRole
  body: string
  sentAt: Date
}

export type Thread = {
  id: string
  title: string
  /** Oldest first */
  messages: Message[]
  /** A reply is being written right now, maybe for a tab that has since closed */
  replying: boolean
}

/**
 * The message Retry would resend: my last message, when nothing follows it. A reply being
 * written, or a send in flight, hides Retry. That's the rule after a failed send and after a
 * reload alike.
 */
export const retryableMessage = (thread: Thread, sending: boolean): Message | null => {
  if (sending || thread.replying) return null
  const last = thread.messages.at(-1)
  return last?.role === 'learner' ? last : null
}
