import { Button } from '@mantine/core'
import type { LearnerMessage, Message, Sense } from '../../domain/conversation'
import { translationOf } from '../../domain/render'
import type { GlossView } from '../../domain/user'
import classes from './Chat.module.css'
import { CorrectionNote } from './CorrectionNote'
import noteClasses from './CorrectionNote.module.css'
import { GlossedReply } from './GlossedReply'
import type { BubbleActions } from './SentenceText'
import type { BubbleControls } from './useGlossBubble'

type Props = {
  message: Message
  lang: string
  senses: ReadonlyMap<number, Sense>
  bubble: BubbleControls
  view: GlossView
  /** Whether this reply shows its translation under it */
  translated: boolean
  onToggleTranslation: (messageId: string) => void
  /** Add to cards in each word's bubble */
  actions?: BubbleActions
  /** Opens Explain my mistake for one of my corrected messages */
  onExplain: (message: LearnerMessage) => void
}

/**
 * One message. A reply shows as plain text until it's glossed, and stays plain if glossing
 * failed (S1-02); once it's done, its words are underlined by meaning group, with Translate
 * under it when its sentences have translations. One of my messages shows its correction under
 * it, when it has one (S1-04).
 */
export const MessageBubble = ({
  message,
  lang,
  senses,
  bubble,
  view,
  translated,
  onToggleTranslation,
  actions,
  onExplain,
}: Props) => {
  if (message.role === 'learner' && message.correction) {
    return (
      <div className={noteClasses.corrected}>
        <div className={`${classes.bubble} ${classes.learner}`} lang={lang}>
          {message.body}
        </div>
        <CorrectionNote
          correction={message.correction}
          lang={lang}
          onExplain={() => onExplain(message)}
        />
      </div>
    )
  }
  if (message.gloss.status !== 'done' || message.gloss.sentences.length === 0) {
    return (
      <div className={`${classes.bubble} ${classes[message.role]}`} lang={lang}>
        {message.body}
      </div>
    )
  }
  const translation = translationOf(message.gloss.sentences)
  return (
    <div className={classes.glossed}>
      <div className={`${classes.bubble} ${classes[message.role]}`} lang={lang}>
        <GlossedReply
          body={message.body}
          sentences={message.gloss.sentences}
          senses={senses}
          bubble={bubble}
          view={view}
          actions={actions}
        />
        {translated && translation && (
          <span className={classes.translation} lang="en">
            {translation}
          </span>
        )}
      </div>
      {translation && (
        <Button
          variant="subtle"
          size="compact-xs"
          aria-expanded={translated}
          onClick={() => onToggleTranslation(message.id)}
        >
          {translated ? 'Hide translation' : 'Translate'}
        </Button>
      )}
    </div>
  )
}
