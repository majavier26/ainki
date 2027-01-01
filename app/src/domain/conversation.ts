import type { Correction } from './correction'
import type { Sentence } from './sentence'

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

/** A word met for the first time in a reply, with the meaning it had there */
export type NewTerm = {
  lexemeId: number
  senseId: number
  sentenceId: number
  /** The base form with its noun class hint, such as "el cerezo" */
  label: string
  gloss: string
}

/**
 * Where a reply's glosses are (S1-02). My own messages are never glossed. A failed gloss leaves
 * the reply readable, without underlines.
 */
export type Gloss =
  | { status: 'none' }
  | { status: 'pending' }
  | { status: 'failed' }
  | { status: 'done'; sentences: Sentence[]; newTerms: NewTerm[] }

type MessageBase = {
  id: string
  body: string
  sentAt: Date
  gloss: Gloss
}

/** One of my messages, with its correction when it wasn't already natural (S1-04) */
export type LearnerMessage = MessageBase & { role: 'learner'; correction: Correction | null }

/** A reply. Partner messages are never corrected */
export type PartnerMessage = MessageBase & { role: 'partner' }

export type Message = LearnerMessage | PartnerMessage

/** A meaning a glossed word or idiom uses, for its bubble */
export type Sense = {
  id: number
  lexemeId: number
  lemma: string
  upos: string
  /** The noun class's article, such as "el" */
  nounClassHint: string | null
  reading: string | null
  /** The word-for-word reading of an idiom */
  literal: string | null
  /** In my gloss language, most common first */
  glosses: readonly string[]
  /** I already have a card for this word with this meaning */
  saved: boolean
}

export type Thread = {
  id: string
  title: string
  /** Oldest first */
  messages: Message[]
  /** Every meaning the thread's sentences point at, by id */
  senses: ReadonlyMap<number, Sense>
  /** A reply is being written right now, maybe for a tab that has since closed */
  replying: boolean
}

/**
 * The message Retry would resend: my last message, when nothing follows it. A reply being
 * written, or a send in flight, hides Retry. That's the rule after a failed send and after a
 * reload alike.
 */
/** The new words of a thread's replies, in the order they first appeared, each word once. */
export const newTermsOf = (thread: Thread): NewTerm[] => {
  const seen = new Set<string>()
  return thread.messages
    .flatMap((message) => (message.gloss.status === 'done' ? message.gloss.newTerms : []))
    .filter((term) => {
      const key = `${term.lexemeId}:${term.senseId}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
}

/** A reply is still being glossed: the thread checks back until it's done or failed. */
export const hasPendingGloss = (thread: Thread): boolean =>
  thread.messages.some((message) => message.gloss.status === 'pending')

export const retryableMessage = (thread: Thread, sending: boolean): Message | null => {
  if (sending || thread.replying) return null
  const last = thread.messages.at(-1)
  return last?.role === 'learner' ? last : null
}
