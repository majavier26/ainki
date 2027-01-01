import type { MistakeCode } from './mistakes'

export type CorrectionOp = 'missing' | 'unnecessary' | 'replaced'

/**
 * One change of a correction (S1-04). Positions are UTF-16 units, the units `text.slice()` uses:
 * start and end in what I wrote (equal for a missing word), betterStart and betterEnd in the
 * better version (equal for a removed word).
 */
export type CorrectionItem = {
  operation: CorrectionOp
  start: number
  end: number
  betterStart: number
  betterEnd: number
  original: string
  replacement: string
  mistakeType: MistakeCode
  /** The rule's topic and the rule, when the item has one (a spelling item may not) */
  topic: string | null
  rule: string | null
  /** One or two sentences in my gloss language, for Explain my mistake */
  note: string
}

/** A more natural version of one of my messages, built by the server from its items */
export type Correction = {
  better: string
  /** In text order */
  items: CorrectionItem[]
  /** I've opened Explain my mistake for it before */
  explained: boolean
}

/** A piece of a text with some ranges marked: a gap is where a missing word goes */
export type TextPiece =
  { kind: 'plain'; text: string } | { kind: 'marked'; text: string } | { kind: 'gap' }

/**
 * Cuts text into plain and marked pieces by UTF-16 ranges that don't overlap. An empty range
 * gives a gap when `gaps` is set, and nothing otherwise. No diffing: the ranges come from the
 * server.
 */
export const markRanges = (
  text: string,
  ranges: readonly { start: number; end: number }[],
  gaps = false,
): TextPiece[] => {
  const pieces: TextPiece[] = []
  let at = 0
  for (const { start, end } of ranges.toSorted((a, b) => a.start - b.start)) {
    if (start === end && !gaps) continue
    if (start > at) pieces.push({ kind: 'plain', text: text.slice(at, start) })
    pieces.push(start === end ? { kind: 'gap' } : { kind: 'marked', text: text.slice(start, end) })
    at = Math.max(at, end)
  }
  if (at < text.length) pieces.push({ kind: 'plain', text: text.slice(at) })
  return pieces
}

/** better, with each item's change marked */
export const betterPieces = (correction: Correction): TextPiece[] =>
  markRanges(
    correction.better,
    correction.items.map((item) => ({ start: item.betterStart, end: item.betterEnd })),
  )

/** What I wrote, with each item's words marked and a gap where a missing word goes */
export const originalPieces = (body: string, correction: Correction): TextPiece[] =>
  markRanges(
    body,
    correction.items.map((item) => ({ start: item.start, end: item.end })),
    true,
  )
