import type { Sense } from './conversation'
import type { Group, Sentence, Word } from './sentence'

/** What a gloss bubble shows, top to bottom. null lines are left out. */
export type BubbleContent = {
  /** The group's meaning in this sentence */
  meaning: string
  /** An idiom's word-for-word reading, in small type under the meaning */
  literal: string | null
  /** The base form with its article (el andén), or the idiom's lemma */
  baseForm: string | null
  reading: string | null
  /** The meaning's other glosses, comma-separated */
  otherGlosses: string | null
}

/**
 * The bubble for a tapped word. An idiom group shows the idiom's own meaning; any other group
 * shows the tapped word's. A word whose sense isn't known shows only the meaning.
 */
export const bubbleContent = (
  group: Group,
  word: Word,
  senses: ReadonlyMap<number, Sense>,
): BubbleContent => {
  const senseId = group.kind === 'idiom' ? group.senseId : word.senseId
  const sense = senseId === null ? undefined : senses.get(senseId)
  const literal =
    group.kind === 'idiom' ? (sense?.literal ?? group.words.map((w) => w.gloss).join(' ')) : null
  if (!sense)
    return { meaning: group.gloss, literal, baseForm: null, reading: null, otherGlosses: null }
  const same = group.gloss.trim().toLowerCase()
  const others = sense.glosses.filter((gloss) => gloss.trim().toLowerCase() !== same)
  return {
    meaning: group.gloss,
    literal,
    baseForm:
      group.kind === 'plain' && sense.nounClassHint
        ? `${sense.nounClassHint} ${sense.lemma}`
        : sense.lemma,
    reading: sense.reading,
    otherGlosses: others.length > 0 ? others.join(', ') : null,
  }
}

/** What a word lookup logs: the sentence, the group, and the lexeme the bubble is about. */
export type Lookup = { sentenceId: number; segment: string; lexemeId: number }

/**
 * The lookup for a word: an idiom is logged with its own lexeme, a plain word with the word's.
 * A word with no lexeme (punctuation-like, or unknown) logs nothing.
 */
export const lookupOf = (sentence: Sentence, groupId: string, word: Word): Lookup | null => {
  const group = sentence.groups.find((candidate) => candidate.id === groupId)
  if (!group) return null
  const lexemeId = group.kind === 'idiom' ? group.lexemeId : word.lexemeId
  return lexemeId === null ? null : { sentenceId: sentence.id, segment: groupId, lexemeId }
}

/** What Add to cards saves: the word and meaning, with the sentence as its example. */
export type NoteTarget = { sentenceId: number; lexemeId: number; senseId: number }

/**
 * The note a word's bubble saves: an idiom group saves the idiom, any other group the tapped
 * word. A word with no lexeme or meaning can't be saved, so it gets no button.
 */
export const noteOf = (sentence: Sentence, groupId: string, word: Word): NoteTarget | null => {
  const group = sentence.groups.find((candidate) => candidate.id === groupId)
  if (!group) return null
  const [lexemeId, senseId] =
    group.kind === 'idiom' ? [group.lexemeId, group.senseId] : [word.lexemeId, word.senseId]
  return lexemeId === null || senseId === null
    ? null
    : { sentenceId: sentence.id, lexemeId, senseId }
}
