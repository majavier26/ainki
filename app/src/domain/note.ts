/** Where a note came from (notes.source) */
export type NoteSource = 'chat' | 'roleplay' | 'news' | 'deck' | 'manual'

/** Which way a card asks: from the word to its meaning, or back */
export type CardDirection = 'recognize' | 'produce'

/** Where a card is in its FSRS schedule (S2-01) */
export type CardState = 'new' | 'learning' | 'review' | 'relearning'

/** What you learn: a word with one meaning, or a sentence */
export type Note = {
  id: string
  front: string
  back: string
  reading: string | null
}
