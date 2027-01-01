import type { MessageRole } from '../../domain/conversation'
import classes from './Chat.module.css'

type Props = { role: MessageRole; body: string; lang: string }

export const MessageBubble = ({ role, body, lang }: Props) => (
  <p className={`${classes.bubble} ${classes[role]}`} lang={lang}>
    {body}
  </p>
)
