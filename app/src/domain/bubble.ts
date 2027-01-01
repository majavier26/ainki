import type { Sense } from './conversation'
import type { Group, Word } from './sentence'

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
