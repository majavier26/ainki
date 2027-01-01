import { type Sentence, type Word, wordText } from './sentence'

/** A piece of a sentence as shown: plain text, or a word that opens its group's bubble. */
export type Run =
  { kind: 'text'; text: string } | { kind: 'word'; text: string; groupId: string; word: Word }

/**
 * Cuts a sentence into runs in reading order. Positions are UTF-16 units, the units
 * text.slice() counts in, so the words are cut straight out of the text. Joining every run's
 * text gives back sentence.text exactly.
 */
export const toRuns = (sentence: Sentence): readonly Run[] => {
  const words = sentence.groups
    .flatMap((group) => group.words.map((word) => ({ groupId: group.id, word })))
    .toSorted((a, b) => a.word.start - b.word.start)
  const runs: Run[] = []
  let cursor = 0
  for (const { groupId, word } of words) {
    if (word.start > cursor)
      runs.push({ kind: 'text', text: sentence.text.slice(cursor, word.start) })
    runs.push({ kind: 'word', text: wordText(sentence, word), groupId, word })
    cursor = word.end
  }
  if (cursor < sentence.text.length) runs.push({ kind: 'text', text: sentence.text.slice(cursor) })
  return runs
}

/** A reply cut into its sentences, with the text between them as the reply has it. */
export type ReplyPart = { kind: 'sentence'; sentence: Sentence } | { kind: 'gap'; text: string }

/**
 * Each sentence is a slice of the reply, so the text between two sentences comes from the
 * reply itself: a space, nothing (Japanese), or a line break. A sentence that can't be found
 * is joined with a space.
 */
export const replyParts = (body: string, sentences: readonly Sentence[]): readonly ReplyPart[] => {
  const parts: ReplyPart[] = []
  let cursor = 0
  sentences.forEach((sentence, index) => {
    const found = body.indexOf(sentence.text, cursor)
    if (found >= 0) {
      if (found > cursor && index > 0) parts.push({ kind: 'gap', text: body.slice(cursor, found) })
      cursor = found + sentence.text.length
    } else if (index > 0) {
      parts.push({ kind: 'gap', text: ' ' })
    }
    parts.push({ kind: 'sentence', sentence })
  })
  return parts
}

/** A reply's translation: its sentences' translations joined with spaces, or null if none has one */
export const translationOf = (sentences: readonly Sentence[]): string | null => {
  const parts = sentences.flatMap((sentence): string[] =>
    sentence.translation ? [sentence.translation] : [],
  )
  return parts.length > 0 ? parts.join(' ') : null
}
