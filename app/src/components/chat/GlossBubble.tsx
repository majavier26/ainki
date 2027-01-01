import type { ReactNode } from 'react'
import { bubbleContent } from '../../domain/bubble'
import type { Sense } from '../../domain/conversation'
import type { Group, Word } from '../../domain/sentence'
import classes from './GlossBubble.module.css'

type Props = {
  group: Group
  word: Word
  senses: ReadonlyMap<number, Sense>
  /** Add to cards, from S1-05 */
  actions?: ReactNode
}

/** What a tapped word's bubble says: its group's meaning here first, then the dictionary's. */
export const GlossBubble = ({ group, word, senses, actions }: Props) => {
  const content = bubbleContent(group, word, senses)
  return (
    <div className={classes.bubble}>
      <p className={classes.meaning}>{content.meaning}</p>
      {content.literal && <p className={classes.literal}>{content.literal}</p>}
      {content.baseForm && (
        <p className={classes.baseForm}>
          {content.baseForm}
          {content.reading && <span className={classes.reading}> {content.reading}</span>}
        </p>
      )}
      {content.otherGlosses && <p className={classes.others}>{content.otherGlosses}</p>}
      {actions}
    </div>
  )
}
