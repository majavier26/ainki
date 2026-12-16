import classes from './Chats.module.css'
import { ConversationsPanel } from './ConversationsPanel'

export const ChatsView = () => (
  <div className={classes.view}>
    <ConversationsPanel />
  </div>
)
