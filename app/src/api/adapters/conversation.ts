import type {
  ConversationSummary,
  Gloss,
  LastMessage,
  Message,
  NewTerm,
  Thread,
} from '../../domain/conversation'
import type { Sentence } from '../../domain/sentence'
import { toSentence } from './sentence'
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

const toNewTerm = (term: NonNullable<MessageRow['new_terms']>[number]): NewTerm => ({
  lexemeId: term.lexeme,
  senseId: term.sense,
  sentenceId: term.sentence,
  label: term.hint ? `${term.hint} ${term.lemma}` : term.lemma,
  gloss: term.gloss,
})

const toGloss = (row: MessageRow): Gloss => {
  switch (row.gloss_status) {
    case undefined:
      return { status: 'none' }
    case 'done':
      return {
        status: 'done',
        sentences: (row.sentences ?? []).map((sentence): Sentence => toSentence(sentence)),
        newTerms: (row.new_terms ?? []).map((term): NewTerm => toNewTerm(term)),
      }
    default:
      return { status: row.gloss_status }
  }
}

export const toMessage = (row: MessageRow): Message => ({
  id: row.id,
  role: row.role,
  body: row.body,
  sentAt: new Date(row.created_at),
  gloss: toGloss(row),
})

export const toThread = (row: ThreadRow): Thread => ({
  id: row.id,
  title: row.title,
  messages: row.messages.map((message): Message => toMessage(message)),
  replying: row.replying,
})
