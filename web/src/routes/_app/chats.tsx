import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_app/chats')({
  staticData: { title: 'Chats' },
  component: ChatsPage,
})

function ChatsPage() {
  return null
}
