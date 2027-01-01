import { createFileRoute } from '@tanstack/react-router'
import { ChatsEmpty } from '../../components/chats/ChatsEmpty'

export const Route = createFileRoute('/_app/chats')({
  staticData: { title: 'Chats' },
  component: ChatsPage,
})

function ChatsPage() {
  return <ChatsEmpty />
}
