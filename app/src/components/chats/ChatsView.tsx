import { IconMessageCircle } from '@tabler/icons-react'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { InfoPage } from '../info/InfoPage'
import { RecentPanel } from './RecentPanel'
import { useStartChat } from './useStartChat'

/** Chats: the hero with Start a chat, then Recent. The Roleplay section joins in S5-01. */
export const ChatsView = () => {
  const { name } = useCurrentLanguage()
  const { start, starting } = useStartChat()

  return (
    <InfoPage
      title={`Talk in ${name}`}
      line="Chat about anything. Claude fixes your mistakes as you go."
      tone="chats"
      icon={IconMessageCircle}
      start={{ kind: 'button', label: 'Start a chat', onClick: start, loading: starting }}
    >
      <RecentPanel />
    </InfoPage>
  )
}
