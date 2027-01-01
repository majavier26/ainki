import { Fragment } from 'react'
import { replyParts } from '../../domain/render'
import type { Sentence } from '../../domain/sentence'
import { SentenceText, type WordTap } from './SentenceText'

type Props = {
  body: string
  sentences: readonly Sentence[]
  onWordTap?: (tap: WordTap) => void
}

/** A glossed reply: its sentences underlined by meaning group, with the reply's own spacing. */
export const GlossedReply = ({ body, sentences, onWordTap }: Props) => (
  <>
    {replyParts(body, sentences).map((part, index) =>
      part.kind === 'gap' ? (
        <Fragment key={index}>{part.text}</Fragment>
      ) : (
        <SentenceText key={part.sentence.id} sentence={part.sentence} onWordTap={onWordTap} />
      ),
    )}
  </>
)
