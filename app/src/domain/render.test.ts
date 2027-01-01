import { describe, expect, it } from 'vitest'
import { replyParts, type Run, toRuns } from './render'
import type { Group, Sentence, Word } from './sentence'

const word = (start: number, end: number, gloss = ''): Word => ({
  start,
  end,
  gloss,
  lexemeId: null,
  senseId: null,
  reading: null,
  feats: {},
  morphs: [],
})

const group = (id: string, ...words: Word[]): Group => ({
  kind: 'plain',
  id,
  gloss: '',
  feats: {},
  words,
})

const sentence = (text: string, ...groups: Group[]): Sentence => ({
  id: 1,
  text,
  translation: null,
  groups,
})

const texts = (runs: readonly Run[]): string[] => runs.map((run) => run.text)

describe('toRuns', () => {
  it('cuts astral characters by UTF-16 units and joins back to the text', () => {
    // 𠮷 is two UTF-16 units
    const s = sentence(
      '𠮷野家で食べた',
      group('s1', word(0, 4)),
      group('s2', word(4, 5)),
      group('s3', word(5, 8)),
    )
    const runs = toRuns(s)

    expect(texts(runs)).toEqual(['𠮷野家', 'で', '食べた'])
    expect(texts(runs).join('')).toBe(s.text)
  })

  it('gives the words of a split idiom one group id', () => {
    // Le echo mucho de menos.
    const s = sentence(
      'Le echo mucho de menos.',
      group('s1', word(0, 2)),
      group('s2', word(3, 7), word(14, 16), word(17, 22)),
      group('s3', word(8, 13)),
    )
    const words = toRuns(s).flatMap((run) => (run.kind === 'word' ? [run] : []))

    expect(words.map((run) => [run.text, run.groupId])).toEqual([
      ['Le', 's1'],
      ['echo', 's2'],
      ['mucho', 's3'],
      ['de', 's2'],
      ['menos', 's2'],
    ])
  })

  it('leaves punctuation and spaces outside any group as text runs', () => {
    const s = sentence('¡Qué bonito!', group('s1', word(1, 4), word(5, 11)))
    const runs = toRuns(s)

    expect(runs.map((run) => [run.kind, run.text])).toEqual([
      ['text', '¡'],
      ['word', 'Qué'],
      ['text', ' '],
      ['word', 'bonito'],
      ['text', '!'],
    ])
    expect(texts(runs).join('')).toBe(s.text)
  })
})

describe('replyParts', () => {
  const first = sentence('¡Qué bonito!')
  const second = sentence('¿Cuándo los vas a ver?')

  it('keeps the text between sentences as the reply has it', () => {
    const parts = replyParts('¡Qué bonito!\n\n¿Cuándo los vas a ver?', [first, second])
    expect(parts.map((part) => (part.kind === 'gap' ? part.text : part.sentence.text))).toEqual([
      '¡Qué bonito!',
      '\n\n',
      '¿Cuándo los vas a ver?',
    ])
  })

  it('joins Japanese sentences with nothing, as written', () => {
    const parts = replyParts('いいね。いつ会う？', [sentence('いいね。'), sentence('いつ会う？')])
    expect(parts.map((part) => part.kind)).toEqual(['sentence', 'sentence'])
  })

  it('joins a sentence it cannot find with a space', () => {
    const parts = replyParts('Something else', [first, second])
    expect(parts.map((part) => (part.kind === 'gap' ? part.text : part.sentence.text))).toEqual([
      '¡Qué bonito!',
      ' ',
      '¿Cuándo los vas a ver?',
    ])
  })
})
