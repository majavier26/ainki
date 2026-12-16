import { IconMessageCircle } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { EmptyState } from '../../components/EmptyState'

export const Route = createFileRoute('/_app/chats')({
  staticData: { title: 'Chats' },
  component: ChatsPage,
})

function ChatsPage() {
  const languageName = useCurrentLanguage().name
  return (
    <EmptyState
      icon={IconMessageCircle}
      title={`Chat with Claude in ${languageName}`}
      body="Replies you can tap word by word, and corrections of what you write."
      arrives="Sprint 1"
    />
  )
}
