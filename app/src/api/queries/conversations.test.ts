import { describe, expect, it } from 'vitest'
import type { Message, Thread } from '../../domain/conversation'
import { toMessage, toThread } from '../adapters/conversation'
import { REPLYING_POLL_MS, threadPollInterval } from './conversations'

const message = (gloss: Message['gloss']): Message => ({
  id: '00000000-0000-4000-8000-00000000d001',
  role: 'partner',
  body: '¡Hola!',
  sentAt: new Date('2027-01-01T09:00:00Z'),
  gloss,
})

const thread = (messages: Message[], replying = false): Thread => ({
  id: '00000000-0000-4000-8000-00000000c001',
  title: 'Hola',
  messages,
  senses: new Map(),
  replying,
})

describe('threadPollInterval', () => {
  it('polls while any reply is pending', () => {
    const glossed = message({ status: 'done', sentences: [], newTerms: [] })
    expect(threadPollInterval(thread([glossed, message({ status: 'pending' })]))).toBe(
      REPLYING_POLL_MS,
    )
  })

  it('polls while a reply is being written', () => {
    expect(threadPollInterval(thread([], true))).toBe(REPLYING_POLL_MS)
  })

  it('stops once every reply is done or failed', () => {
    const done = message({ status: 'done', sentences: [], newTerms: [] })
    expect(threadPollInterval(thread([done, message({ status: 'failed' })]))).toBe(false)
    expect(threadPollInterval(thread([message({ status: 'none' })]))).toBe(false)
    expect(threadPollInterval(undefined)).toBe(false)
  })
})

describe('toMessage', () => {
  const row = {
    id: '00000000-0000-4000-8000-00000000d001',
    role: 'partner' as const,
    body: 'Hola.',
    created_at: '2027-01-01T09:00:00Z',
  }

  it('a message without a status is mine, never glossed', () => {
    expect(toMessage({ ...row, role: 'learner' }).gloss).toEqual({ status: 'none' })
  })

  it('pending and failed replies carry no sentences', () => {
    expect(toMessage({ ...row, gloss_status: 'pending' }).gloss).toEqual({ status: 'pending' })
    expect(toMessage({ ...row, gloss_status: 'failed' }).gloss).toEqual({ status: 'failed' })
  })

  it('a glossed reply carries its sentences and new words', () => {
    const gloss = toMessage({
      ...row,
      gloss_status: 'done',
      sentences: [
        {
          id: 7,
          language_code: 'es',
          text: 'Hola.',
          translation: 'Hello.',
          position: 0,
          segments: [
            {
              id: 's1',
              gloss: 'hello',
              feats: {},
              words: [{ start: 0, end: 4, gloss: 'hello', lexeme: 3, feats: {} }],
            },
          ],
        },
      ],
      new_terms: [{ lexeme: 3, sense: 30, sentence: 7, lemma: 'hola', gloss: 'hello' }],
    }).gloss
    if (gloss.status !== 'done') throw new Error('expected a glossed reply')
    expect(gloss.sentences.map((sentence) => sentence.translation)).toEqual(['Hello.'])
    expect(gloss.newTerms).toEqual([
      { lexemeId: 3, senseId: 30, sentenceId: 7, label: 'hola', gloss: 'hello' },
    ])
  })
})

describe('toThread', () => {
  it('turns senses into a map by id', () => {
    const thread = toThread({
      id: '00000000-0000-4000-8000-00000000c001',
      title: 'Hola',
      messages: [],
      replying: false,
      senses: [
        {
          id: 30,
          lexeme_id: 3,
          lemma: 'verdad',
          upos: 'NOUN',
          noun_class_hint: 'la',
          glosses: ['truth'],
          saved: true,
        },
      ],
    })
    expect(thread.senses.get(30)).toEqual({
      id: 30,
      lexemeId: 3,
      lemma: 'verdad',
      upos: 'NOUN',
      nounClassHint: 'la',
      reading: null,
      literal: null,
      glosses: ['truth'],
      saved: true,
    })
  })
})
