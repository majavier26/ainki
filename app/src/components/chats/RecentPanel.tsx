import { useSuspenseQuery } from '@tanstack/react-query'
import { conversationsQuery } from '../../api/queries/conversations'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import classes from './Chats.module.css'
import { ConversationRow } from './ConversationRow'

/** My chats in the current language, newest first. The hero above is the call to action. */
export const RecentPanel = () => {
  const { id: userLanguageId } = useCurrentLanguage()
  const { data: conversations } = useSuspenseQuery(conversationsQuery(userLanguageId))
  const now = new Date()

  return (
    <section className={classes.recent} aria-labelledby="recent-heading">
      <h2 id="recent-heading" className={classes.heading}>
        Recent
      </h2>
      {conversations.length === 0 ? (
        <p className={classes.none}>Your chats will show here.</p>
      ) : (
        <ul className={classes.list}>
          {conversations.map((conversation) => (
            <li key={conversation.id} className={classes.item}>
              <ConversationRow conversation={conversation} now={now} />
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
