import { Center, Loader } from '@mantine/core'
import { createFileRoute } from '@tanstack/react-router'
import { conversationsQuery } from '../../api/queries/conversations'
import { meQuery } from '../../api/queries/me'
import { ChatsView } from '../../components/chats/ChatsView'

export const Route = createFileRoute('/_app/chats/')({
  staticData: { title: 'Chats' },
  loader: async ({ context }) => {
    const me = await context.queryClient.ensureQueryData(meQuery)
    // The layout's guard has already sent anyone without a current language to /welcome
    if (me?.currentLanguage) {
      await context.queryClient.ensureQueryData(conversationsQuery(me.currentLanguage.id))
    }
  },
  pendingComponent: ChatsSkeleton,
  component: ChatsPage,
})

function ChatsSkeleton() {
  return (
    <Center py="xl">
      <Loader />
    </Center>
  )
}

function ChatsPage() {
  return <ChatsView />
}
