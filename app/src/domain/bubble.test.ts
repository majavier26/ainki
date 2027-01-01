import { describe, expect, it } from 'vitest'
import { noteOf } from './bubble'
import type { Sentence, Word } from './sentence'

const word = (start: number, end: number, ids: Partial<Word> = {}): Word => ({
  start,
  end,
  gloss: 'x',
  lexemeId: null,
  senseId: null,
  reading: null,
  feats: {},
  morphs: [],
  ...ids,
})

// Por favor ve. An idiom (s1) and a plain word (s2)
const sentence = (idiomSense: number | null): Sentence => ({
  id: 9,
  text: 'Por favor ve.',
  translation: 'Please go.',
  groups: [
    {
      kind: 'idiom',
      id: 's1',
      lexemeId: 100,
      senseId: idiomSense,
      gloss: 'please',
      feats: {},
      words: [word(0, 3), word(4, 9, { lexemeId: 5, senseId: 50 })],
    },
    {
      kind: 'plain',
      id: 's2',
      gloss: 'go',
      feats: {},
      words: [word(10, 12, { lexemeId: 6, senseId: 60 })],
    },
  ],
})

describe('noteOf', () => {
  it('a plain word saves its own word and meaning, with the sentence', () => {
    const s = sentence(1000)
    expect(noteOf(s, 's2', word(10, 12, { lexemeId: 6, senseId: 60 }))).toEqual({
      sentenceId: 9,
      lexemeId: 6,
      senseId: 60,
    })
  })

  it('a word of an idiom group saves the idiom', () => {
    const s = sentence(1000)
    expect(noteOf(s, 's1', word(4, 9, { lexemeId: 5, senseId: 50 }))).toEqual({
      sentenceId: 9,
      lexemeId: 100,
      senseId: 1000,
    })
  })

  it('nothing to save without a word or a meaning', () => {
    expect(noteOf(sentence(null), 's1', word(0, 3))).toBeNull()
    expect(noteOf(sentence(1000), 's2', word(10, 12, { lexemeId: 6 }))).toBeNull()
    expect(noteOf(sentence(1000), 's9', word(10, 12))).toBeNull()
  })
})
