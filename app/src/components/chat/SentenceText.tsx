import { Popover } from '@mantine/core'
import { type ReactNode, useState } from 'react'
import type { Sense } from '../../domain/conversation'
import { toRuns } from '../../domain/render'
import type { Sentence, Word } from '../../domain/sentence'
import type { GlossView } from '../../domain/user'
import { GlossBubble } from './GlossBubble'
import classes from './SentenceText.module.css'
import type { BubbleControls } from './useGlossBubble'

/** Neighbouring groups cycle through three underline tones, so they can be told apart. */
const TONES = [classes.tone1, classes.tone2, classes.tone3]

export type WordTap = { sentence: Sentence; groupId: string; word: Word }

/** What goes at the foot of a word's bubble: Add to cards (S1-05) */
export type BubbleActions = (tap: WordTap) => ReactNode

/** Which word's bubble is open: one per thread, and the thread owns it. */
export type OpenWord = { sentenceId: number; start: number }

export const isOpen = (open: OpenWord | null, sentence: Sentence, word: Word): boolean =>
  open !== null && open.sentenceId === sentence.id && open.start === word.start

type Props = {
  sentence: Sentence
  senses: ReadonlyMap<number, Sense>
  bubble: BubbleControls
  /** Word by word puts each word's own gloss under it */
  view: GlossView
  actions?: BubbleActions
}

/**
 * One glossed sentence: every word a button underlined by its meaning group. Hovering or
 * focusing a word highlights every word of its group, even a split one (echo … de menos).
 * Tapping a word pins its group's bubble; a mouse resting on a word shows it too. Every word
 * sits in a Popover, so opening one never remounts the button and focus stays on it.
 */
export const SentenceText = ({ sentence, senses, bubble, view, actions }: Props) => {
  const [active, setActive] = useState<string | null>(null)
  const groups = new Map(sentence.groups.map((group) => [group.id, group]))
  const tone = new Map(
    sentence.groups.map((group, index) => [group.id, TONES[index % TONES.length]]),
  )

  return (
    <span className={classes.sentence} data-view={view}>
      {toRuns(sentence).map((run, index) => {
        if (run.kind === 'text') return <span key={index}>{run.text}</span>
        const group = groups.get(run.groupId)
        const opened = isOpen(bubble.open, sentence, run.word)
        const tap: WordTap = { sentence, groupId: run.groupId, word: run.word }
        return (
          <Popover
            key={index}
            opened={opened}
            onDismiss={bubble.close}
            position="bottom"
            withArrow
            shadow="md"
            middlewares={{ flip: true, shift: { padding: 8 } }}
            trapFocus={false}
            returnFocus
          >
            <Popover.Target>
              <button
                type="button"
                className={`${classes.word} ${tone.get(run.groupId) ?? ''}`}
                data-group={run.groupId}
                data-active={active === run.groupId || opened || undefined}
                aria-expanded={opened}
                onPointerEnter={(event) => {
                  setActive(run.groupId)
                  // Touch has no hover: mobile browsers fake one right before a tap
                  if (event.pointerType === 'mouse') bubble.hover(tap)
                }}
                onPointerLeave={(event) => {
                  setActive(null)
                  if (event.pointerType === 'mouse') bubble.leave()
                }}
                onFocus={() => setActive(run.groupId)}
                onBlur={() => setActive(null)}
                onClick={() => bubble.tap(tap)}
                // Focus stays on the word, and Mantine only hears Escape inside the bubble
                onKeyDown={(event) => {
                  if (event.key === 'Escape' && opened) bubble.close()
                }}
              >
                {view === 'word_by_word' ? (
                  <span className={classes.stack}>
                    <span>{run.text}</span>
                    {/* The bubble says it too; read aloud, the word's name stays the word */}
                    <span className={classes.under} aria-hidden>
                      {run.word.gloss}
                    </span>
                  </span>
                ) : (
                  run.text
                )}
              </button>
            </Popover.Target>
            <Popover.Dropdown
              onPointerEnter={(event) => {
                if (event.pointerType === 'mouse') bubble.stay()
              }}
              onPointerLeave={(event) => {
                if (event.pointerType === 'mouse') bubble.leave()
              }}
            >
              {group && (
                <GlossBubble
                  group={group}
                  word={run.word}
                  senses={senses}
                  actions={actions?.(tap)}
                />
              )}
            </Popover.Dropdown>
          </Popover>
        )
      })}
    </span>
  )
}
