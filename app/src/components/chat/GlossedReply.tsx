import { Fragment } from 'react'
import { replyParts } from '../../domain/render'
import type { Sense } from '../../domain/conversation'
import type { Sentence } from '../../domain/sentence'
import type { GlossView } from '../../domain/user'
import { type BubbleActions, SentenceText } from './SentenceText'
import type { BubbleControls } from './useGlossBubble'

type Props = {
  body: string
  sentences: readonly Sentence[]
  senses: ReadonlyMap<number, Sense>
  bubble: BubbleControls
  view: GlossView
  actions?: BubbleActions
}

/** A glossed reply: its sentences underlined by meaning group, with the reply's own spacing. */
export const GlossedReply = ({ body, sentences, senses, bubble, view, actions }: Props) => (
  <>
    {replyParts(body, sentences).map((part, index) =>
      part.kind === 'gap' ? (
        <Fragment key={index}>{part.text}</Fragment>
      ) : (
        <SentenceText
          key={part.sentence.id}
          sentence={part.sentence}
          senses={senses}
          bubble={bubble}
          view={view}
          actions={actions}
        />
      ),
    )}
  </>
)
