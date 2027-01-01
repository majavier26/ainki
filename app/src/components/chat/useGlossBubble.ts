import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { OpenWord, WordTap } from './SentenceText'

/**
 * How long after the mouse leaves a word or its bubble the bubble closes: long enough to cross
 * the gap into the bubble. Hovering opens it at once.
 */
export const HOVER_CLOSE_MS = 150

/** The open bubble: pinned by a tap or click, or shown while a mouse rests on the word. */
export type OpenBubble = OpenWord & { pinned: boolean }

export type BubbleControls = {
  open: OpenBubble | null
  /** A tap or click: pins the word's bubble, or closes it if it's already pinned */
  tap: (tap: WordTap) => void
  /** A mouse reaches a word (touch never hovers): its bubble opens at once */
  hover: (tap: WordTap) => void
  /** The mouse left a word or its bubble */
  leave: () => void
  /** The mouse entered the open bubble: keep it */
  stay: () => void
  close: () => void
}

const key = (tap: WordTap): OpenWord => ({ sentenceId: tap.sentence.id, start: tap.word.start })

const same = (a: OpenWord | null, b: OpenWord): boolean =>
  a !== null && a.sentenceId === b.sentenceId && a.start === b.start

/** One bubble per thread: which word it's on, and whether it's pinned. */
export const useGlossBubble = (): BubbleControls => {
  const [open, setOpen] = useState<OpenBubble | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const cancel = useCallback(() => {
    if (timer.current !== null) clearTimeout(timer.current)
    timer.current = null
  }, [])
  useEffect(() => cancel, [cancel])

  const tap = useCallback(
    (tapped: WordTap) => {
      cancel()
      const word = key(tapped)
      setOpen((current) =>
        same(current, word) && current?.pinned ? null : { ...word, pinned: true },
      )
    },
    [cancel],
  )

  const hover = useCallback(
    (hovered: WordTap) => {
      cancel()
      const word = key(hovered)
      setOpen((current) => (current?.pinned ? current : { ...word, pinned: false }))
    },
    [cancel],
  )

  const leave = useCallback(() => {
    cancel()
    timer.current = setTimeout(() => {
      setOpen((current) => (current?.pinned ? current : null))
    }, HOVER_CLOSE_MS)
  }, [cancel])

  const close = useCallback(() => {
    cancel()
    setOpen(null)
  }, [cancel])

  return useMemo(
    () => ({ open, tap, hover, leave, stay: cancel, close }),
    [open, tap, hover, leave, cancel, close],
  )
}
