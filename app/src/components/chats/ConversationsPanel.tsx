import { IconMessageCircle } from '@tabler/icons-react'
import { useSuspenseQuery } from '@tanstack/react-query'
import { conversationsQuery } from '../../api/queries/conversations'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { EmptyState } from '../EmptyState'
import classes from './Chats.module.css'
import { ConversationRow } from './ConversationRow'
import { NewChatButton } from './NewChatButton'

export const ConversationsPanel = () => {
  const { id: userLanguageId, name: languageName } = useCurrentLanguage()
  const { data: conversations } = useSuspenseQuery(conversationsQuery(userLanguageId))
  const now = new Date()

  if (conversations.length === 0) {
    return (
      <EmptyState
        icon={IconMessageCircle}
        title={`Chat with Claude in ${languageName}`}
        body="Write anything to start. Claude answers at your level."
        action={<NewChatButton />}
      />
    )
  }

  return (
    <>
      <NewChatButton />
      <ul className={classes.list} aria-label="Your chats">
        {conversations.map((conversation) => (
          <li key={conversation.id} className={classes.item}>
            <ConversationRow conversation={conversation} now={now} />
          </li>
        ))}
      </ul>
    </>
  )
}
