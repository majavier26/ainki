import type { Message, Sense } from '../../domain/conversation'
import classes from './Chat.module.css'
import { GlossedReply } from './GlossedReply'
import type { BubbleControls } from './useGlossBubble'

type Props = {
  message: Message
  lang: string
  senses: ReadonlyMap<number, Sense>
  bubble: BubbleControls
}

/**
 * One message. A reply shows as plain text until it's glossed, and stays plain if glossing
 * failed (S1-02); once it's done, its words are underlined by meaning group.
 */
export const MessageBubble = ({ message, lang, senses, bubble }: Props) => (
  <div className={`${classes.bubble} ${classes[message.role]}`} lang={lang}>
    {message.gloss.status === 'done' && message.gloss.sentences.length > 0 ? (
      <GlossedReply
        body={message.body}
        sentences={message.gloss.sentences}
        senses={senses}
        bubble={bubble}
      />
    ) : (
      message.body
    )}
  </div>
)
