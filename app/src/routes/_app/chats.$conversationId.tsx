import { createFileRoute } from '@tanstack/react-router'

// The thread itself, with the composer and streaming, lands in LOCAL-0604
export const Route = createFileRoute('/_app/chats/$conversationId')({
  staticData: { fullScreen: true, title: 'Chat' },
  component: ThreadPage,
})

function ThreadPage() {
  return null
}
