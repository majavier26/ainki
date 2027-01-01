import type {
  ConversationSummary,
  Gloss,
  LastMessage,
  Message,
  NewTerm,
  Sense,
  Thread,
} from '../../domain/conversation'
import type { Correction, CorrectionItem } from '../../domain/correction'
import type { Sentence } from '../../domain/sentence'
import { toSentence } from './sentence'
import type {
  ConversationSummaryRow,
  CorrectionRow,
  MessageRow,
  SenseRow,
  ThreadRow,
} from '../schemas/conversation'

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

export const toCorrection = (row: CorrectionRow): Correction => ({
  better: row.better,
  items: row.items.map((item): CorrectionItem => ({
    operation: item.operation,
    start: item.start,
    end: item.end,
    betterStart: item.better_start,
    betterEnd: item.better_end,
    original: item.original,
    replacement: item.replacement,
    mistakeType: item.mistake_type,
    topic: item.topic ?? null,
    rule: item.rule ?? null,
    note: item.note,
  })),
  explained: row.explained,
})

export const toMessage = (row: MessageRow): Message => {
  const base = {
    id: row.id,
    body: row.body,
    sentAt: new Date(row.created_at),
    gloss: toGloss(row),
  }
  return row.role === 'learner'
    ? { ...base, role: 'learner', correction: row.correction ? toCorrection(row.correction) : null }
    : { ...base, role: 'partner' }
}

const toSense = (row: SenseRow): Sense => ({
  id: row.id,
  lexemeId: row.lexeme_id,
  lemma: row.lemma,
  upos: row.upos,
  nounClassHint: row.noun_class_hint ?? null,
  reading: row.reading ?? null,
  literal: row.literal ?? null,
  glosses: row.glosses,
  saved: row.saved,
})

export const toThread = (row: ThreadRow): Thread => ({
  id: row.id,
  title: row.title,
  messages: row.messages.map((message): Message => toMessage(message)),
  senses: new Map(row.senses.map((sense): [number, Sense] => [sense.id, toSense(sense)])),
  replying: row.replying,
})
