import { Button } from '@mantine/core'
import { IconRefresh } from '@tabler/icons-react'
import { useLayoutEffect, useRef, useState } from 'react'
import type { LearnerMessage, Message, Sense } from '../../domain/conversation'
import type { GlossView } from '../../domain/user'
import { useLogWordLookup } from '../../api/queries/wordLookups'
import classes from './Chat.module.css'
import { ExplainMistakeDialog } from './ExplainMistakeDialog'
import { MessageBubble } from './MessageBubble'
import { ReplyBubble } from './ReplyBubble'
import type { BubbleActions } from './SentenceText'
import { useGlossBubble } from './useGlossBubble'

type Props = {
  messages: Message[]
  /** The meanings the glossed replies use, for their bubbles */
  senses: ReadonlyMap<number, Sense>
  view: GlossView
  /** The reply being written: its text so far, '' for dots, null for no bubble */
  replyText: string | null
  /** My last message, when Retry should show under it */
  retryable: Message | null
  error: string | null
  onRetry: (message: Message) => void
  lang: string
  languageName: string
  /** Add to cards in each word's bubble */
  bubbleActions?: BubbleActions
  /** Records the first time Explain my mistake opens for a message */
  onExplained: (messageId: string) => void
}

/** How close to the bottom still counts as reading the newest message */
const NEAR_BOTTOM_PX = 48

export const MessageList = ({
  messages,
  senses,
  view,
  replyText,
  retryable,
  error,
  onRetry,
  lang,
  languageName,
  bubbleActions,
  onExplained,
}: Props) => {
  const scroller = useRef<HTMLDivElement>(null)
  // One gloss bubble for the whole thread
  const bubble = useGlossBubble(useLogWordLookup())
  // Which replies show their translation: local to this visit, never saved
  const [translated, setTranslated] = useState<ReadonlySet<string>>(new Set())
  const toggleTranslation = (messageId: string) =>
    setTranslated((shown) => {
      const next = new Set(shown)
      if (!next.delete(messageId)) next.add(messageId)
      return next
    })
  // The message whose Explain my mistake is open. Its id, so the dialog reads the cached message
  const [explaining, setExplaining] = useState<string | null>(null)
  const explained = messages.find(
    (message): message is LearnerMessage => message.role === 'learner' && message.id === explaining,
  )
  const openExplain = (message: LearnerMessage) => {
    setExplaining(message.id)
    // Only the first time: the cache says explained from then on
    if (message.correction && !message.correction.explained) onExplained(message.id)
  }
  // Follows new text unless I've scrolled up to read. True on open, so it starts at the bottom
  const stuck = useRef(true)

  useLayoutEffect(() => {
    const el = scroller.current
    if (el && stuck.current) el.scrollTop = el.scrollHeight
  }, [messages.length, replyText])

  const onScroll = () => {
    const el = scroller.current
    if (el) stuck.current = el.scrollHeight - el.scrollTop - el.clientHeight < NEAR_BOTTOM_PX
  }

  return (
    <div ref={scroller} className={classes.messages} onScroll={onScroll}>
      {messages.length === 0 && replyText === null && (
        <p className={classes.start}>Write anything in {languageName} to start.</p>
      )}
      {messages.map((message) => (
        <MessageBubble
          key={message.id}
          message={message}
          lang={lang}
          senses={senses}
          bubble={bubble}
          view={view}
          translated={translated.has(message.id)}
          onToggleTranslation={toggleTranslation}
          actions={bubbleActions}
          onExplain={openExplain}
        />
      ))}
      {replyText !== null && <ReplyBubble text={replyText} lang={lang} />}
      {retryable && (
        <div className={classes.retry}>
          {error && (
            <p className={classes.error} role="alert">
              {error}
            </p>
          )}
          <Button
            variant="light"
            size="xs"
            leftSection={<IconRefresh size={14} />}
            onClick={() => onRetry(retryable)}
          >
            Retry
          </Button>
        </div>
      )}
      <ExplainMistakeDialog
        message={explained ?? null}
        lang={lang}
        onClose={() => setExplaining(null)}
      />
    </div>
  )
}
