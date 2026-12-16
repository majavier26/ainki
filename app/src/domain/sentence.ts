export type Feats = Readonly<Record<string, string>>

export type Morph = {
  form: string
  gloss: string
  lexemeId: number | null
  slot: number | null
}

export type Word = {
  start: number
  end: number
  gloss: string
  lexemeId: number | null
  senseId: number | null
  reading: string | null
  feats: Feats
  morphs: readonly Morph[]
}

export type Group =
  | {
      kind: 'idiom'
      id: string
      lexemeId: number
      senseId: number | null
      gloss: string
      feats: Feats
      words: readonly Word[]
    }
  | { kind: 'plain'; id: string; gloss: string; feats: Feats; words: readonly Word[] }

export type Sentence = {
  id: number
  text: string
  translation: string | null
  groups: readonly Group[]
}

/** The word as written. Positions are UTF-16 units, the units text.slice() counts in. */
export const wordText = (sentence: Sentence, word: Word): string =>
  sentence.text.slice(word.start, word.end)
