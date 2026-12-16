import type { Group, Morph, Sentence, Word } from '../../domain/sentence'
import type { MorphRow, SegmentRow, SentenceRow, WordRow } from '../schemas/sentence'

const toMorph = (row: MorphRow): Morph => ({
  form: row.form,
  gloss: row.gloss,
  lexemeId: row.lexeme ?? null,
  slot: row.slot ?? null,
})

const toWord = (row: WordRow): Word => ({
  start: row.start,
  end: row.end,
  gloss: row.gloss,
  lexemeId: row.lexeme ?? null,
  senseId: row.sense ?? null,
  reading: row.reading ?? null,
  feats: row.feats,
  morphs: (row.morphs ?? []).map((morph): Morph => toMorph(morph)),
})

const toGroup = (row: SegmentRow): Group => {
  const words = row.words.map((word): Word => toWord(word))
  if (row.lexeme !== undefined) {
    return {
      kind: 'idiom',
      id: row.id,
      lexemeId: row.lexeme,
      senseId: row.sense ?? null,
      gloss: row.gloss,
      feats: row.feats,
      words,
    }
  }
  return { kind: 'plain', id: row.id, gloss: row.gloss, feats: row.feats, words }
}

export const toSentence = (row: SentenceRow): Sentence => ({
  id: row.id,
  text: row.text,
  translation: row.translation ?? null,
  groups: row.segments.map((segment): Group => toGroup(segment)),
})
