import { Link } from '@tanstack/react-router'
import type { ConversationSummary, LastMessage } from '../../domain/conversation'
import { formatWhen } from '../../lib/formatWhen'
import classes from './Chats.module.css'

type Props = { conversation: ConversationSummary; now: Date }

const preview = (last: LastMessage | null): string => {
  if (!last) return 'No messages yet'
  switch (last.role) {
    case 'learner':
      return `You: ${last.body}`
    case 'partner':
      return last.body
  }
}

export const ConversationRow = ({ conversation, now }: Props) => (
  <Link
    to="/chats/$conversationId"
    params={{ conversationId: conversation.id }}
    className={classes.row}
  >
    <span className={classes.title}>{conversation.title}</span>
    <time className={classes.when} dateTime={conversation.updatedAt.toISOString()}>
      {formatWhen(conversation.updatedAt, now)}
    </time>
    <span className={classes.last}>{preview(conversation.lastMessage)}</span>
  </Link>
)
