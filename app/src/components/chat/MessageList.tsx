import { Button } from '@mantine/core'
import { IconRefresh } from '@tabler/icons-react'
import { useLayoutEffect, useRef } from 'react'
import type { Message, Sense } from '../../domain/conversation'
import classes from './Chat.module.css'
import { MessageBubble } from './MessageBubble'
import { ReplyBubble } from './ReplyBubble'
import { useGlossBubble } from './useGlossBubble'

type Props = {
  messages: Message[]
  /** The meanings the glossed replies use, for their bubbles */
  senses: ReadonlyMap<number, Sense>
  /** The reply being written: its text so far, '' for dots, null for no bubble */
  replyText: string | null
  /** My last message, when Retry should show under it */
  retryable: Message | null
  error: string | null
  onRetry: (message: Message) => void
  lang: string
  languageName: string
}

/** How close to the bottom still counts as reading the newest message */
const NEAR_BOTTOM_PX = 48

export const MessageList = ({
  messages,
  senses,
  replyText,
  retryable,
  error,
  onRetry,
  lang,
  languageName,
}: Props) => {
  const scroller = useRef<HTMLDivElement>(null)
  // One gloss bubble for the whole thread
  const bubble = useGlossBubble()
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
    </div>
  )
}
