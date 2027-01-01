import { Center, Loader } from '@mantine/core'
import { createFileRoute } from '@tanstack/react-router'
import { threadQuery } from '../../api/queries/conversations'
import { meQuery } from '../../api/queries/me'
import { ThreadView } from '../../components/chat/ThreadView'

export const Route = createFileRoute('/_app/chats/$conversationId')({
  staticData: { fullScreen: 'phone', aside: true, title: 'Chat' },
  loader: async ({ context, params }) => {
    const me = await context.queryClient.ensureQueryData(meQuery)
    // The layout's guard has already sent anyone without a current language to /welcome
    if (me?.currentLanguage) {
      await context.queryClient.ensureQueryData(
        threadQuery(me.currentLanguage.id, params.conversationId),
      )
    }
  },
  pendingComponent: ThreadSkeleton,
  component: ThreadPage,
})

function ThreadSkeleton() {
  return (
    <Center py="xl">
      <Loader />
    </Center>
  )
}

function ThreadPage() {
  const { conversationId } = Route.useParams()
  return <ThreadView conversationId={conversationId} />
}
