import { useState } from 'react'
import { toRuns } from '../../domain/render'
import type { Sentence, Word } from '../../domain/sentence'
import classes from './SentenceText.module.css'

/** Neighbouring groups cycle through three underline tones, so they can be told apart. */
const TONES = [classes.tone1, classes.tone2, classes.tone3]

export type WordTap = { sentence: Sentence; groupId: string; word: Word; anchor: HTMLElement }

type Props = {
  sentence: Sentence
  onWordTap?: (tap: WordTap) => void
}

/**
 * One glossed sentence: every word a button underlined by its meaning group. Hovering or
 * focusing a word highlights every word of its group, even a split one (echo … de menos).
 */
export const SentenceText = ({ sentence, onWordTap }: Props) => {
  const [active, setActive] = useState<string | null>(null)
  const tone = new Map(
    sentence.groups.map((group, index) => [group.id, TONES[index % TONES.length]]),
  )

  return (
    <span className={classes.sentence}>
      {toRuns(sentence).map((run, index) =>
        run.kind === 'text' ? (
          <span key={index}>{run.text}</span>
        ) : (
          <button
            key={index}
            type="button"
            className={`${classes.word} ${tone.get(run.groupId) ?? ''}`}
            data-group={run.groupId}
            data-active={active === run.groupId || undefined}
            onMouseEnter={() => setActive(run.groupId)}
            onMouseLeave={() => setActive(null)}
            onFocus={() => setActive(run.groupId)}
            onBlur={() => setActive(null)}
            onClick={(event) =>
              onWordTap?.({
                sentence,
                groupId: run.groupId,
                word: run.word,
                anchor: event.currentTarget,
              })
            }
          >
            {run.text}
          </button>
        ),
      )}
    </span>
  )
}
