import { describe, expect, it } from 'vitest'
import { wordText } from '../../domain/sentence'
import { sentenceRowSchema } from '../schemas/sentence'
import { toSentence } from './sentence'

// The same examples as api/tests/test_contract.py, as the API sends them (exclude_none)
const yoshinoya = {
  id: 1,
  language_code: 'ja',
  text: '𠮷野家で食べた',
  translation: 'I ate at Yoshinoya.',
  position: 0,
  segments: [
    {
      id: 's1',
      gloss: 'Yoshinoya',
      feats: {},
      words: [{ start: 0, end: 4, gloss: 'Yoshinoya', feats: {} }],
    },
    { id: 's2', gloss: 'at', feats: {}, words: [{ start: 4, end: 5, gloss: 'at', feats: {} }] },
    {
      id: 's3',
      gloss: 'ate',
      feats: {},
      words: [{ start: 5, end: 8, gloss: 'ate', reading: 'たべた', feats: {} }],
    },
  ],
}

const idiom = {
  id: 2,
  language_code: 'es',
  text: 'Le echo mucho de menos.',
  position: 0,
  segments: [
    { id: 's1', gloss: 'him', feats: {}, words: [{ start: 0, end: 2, gloss: 'him', feats: {} }] },
    {
      id: 's2',
      gloss: 'I miss',
      lexeme: 5120,
      sense: 9,
      feats: { Mood: 'Ind', Tense: 'Pres' },
      words: [
        { start: 3, end: 7, gloss: 'throw', feats: { Person: '1' } },
        { start: 14, end: 16, gloss: 'of', feats: {} },
        { start: 17, end: 22, gloss: 'less', feats: {} },
      ],
    },
    {
      id: 's3',
      gloss: 'a lot',
      feats: {},
      words: [{ start: 8, end: 13, gloss: 'a lot', feats: {} }],
    },
  ],
}

/** A copy of the row whose first word has `extra` merged in. */
const withFirstWord = (row: typeof yoshinoya, extra: Record<string, unknown>): unknown => ({
  ...row,
  segments: row.segments.map((segment, i) =>
    i === 0
      ? {
          ...segment,
          words: segment.words.map((word, j) => (j === 0 ? { ...word, ...extra } : word)),
        }
      : segment,
  ),
})

describe('sentence schema and adapter', () => {
  it('parses and adapts the 𠮷 example, cutting words by UTF-16 units', () => {
    const sentence = toSentence(sentenceRowSchema.parse(yoshinoya))

    const words = sentence.groups.flatMap((group) => group.words)
    expect(words.map((word) => wordText(sentence, word))).toEqual(['𠮷野家', 'で', '食べた'])
    expect(sentence.groups.every((group) => group.kind === 'plain')).toBe(true)
    expect(words[2]?.reading).toBe('たべた')
    expect(words[0]?.reading).toBeNull()
    expect(words[0]?.morphs).toEqual([])
  })

  it('turns a group with a lexeme into an idiom, and fills missing optionals', () => {
    const sentence = toSentence(sentenceRowSchema.parse(idiom))
    const group = sentence.groups[1]

    expect(sentence.translation).toBeNull()
    expect(group?.kind).toBe('idiom')
    if (group?.kind !== 'idiom') return
    expect([group.lexemeId, group.senseId]).toEqual([5120, 9])
    expect(group.words.map((word) => wordText(sentence, word))).toEqual(['echo', 'de', 'menos'])
    expect(sentence.groups[0]?.kind).toBe('plain')
  })

  it('rejects an extra key', () => {
    expect(sentenceRowSchema.safeParse(withFirstWord(yoshinoya, { lemma: '𠮷野家' })).success).toBe(
      false,
    )
  })

  it('rejects null where the API should leave a key out', () => {
    // The bug exclude_none prevents: Zod's .optional() refuses null
    expect(sentenceRowSchema.safeParse(withFirstWord(yoshinoya, { reading: null })).success).toBe(
      false,
    )
  })
})
