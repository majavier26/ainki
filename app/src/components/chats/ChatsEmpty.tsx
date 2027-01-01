import { IconMessageCircle } from '@tabler/icons-react'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { ComingSoon } from '../info/ComingSoon'
import { InfoPage } from '../info/InfoPage'

/** Chats until Sprint 1 builds them: the hero, with Start a chat not yet working. */
export const ChatsEmpty = () => {
  const { name } = useCurrentLanguage()
  return (
    <InfoPage
      title={`Talk in ${name}`}
      line="Chat about anything. Claude fixes your mistakes as you go."
      tone="chats"
      icon={IconMessageCircle}
      start={{ kind: 'button', label: 'Start a chat', onClick: () => {}, disabled: true }}
    >
      <ComingSoon
        body="Replies you can tap word by word, and corrections of what you write."
        arrives="Sprint 1"
      />
    </InfoPage>
  )
}
