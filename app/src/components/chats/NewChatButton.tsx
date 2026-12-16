import { Button } from '@mantine/core'
import { IconPlus } from '@tabler/icons-react'
import { useNavigate } from '@tanstack/react-router'
import { useCreateConversation } from '../../api/queries/conversations'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'

/** Starts an empty chat and opens it. */
export const NewChatButton = () => {
  const { id: userLanguageId } = useCurrentLanguage()
  const createConversation = useCreateConversation(userLanguageId)
  const navigate = useNavigate()

  const start = () => {
    createConversation.mutate(undefined, {
      onSuccess: (created) =>
        navigate({ to: '/chats/$conversationId', params: { conversationId: created.id } }),
    })
  }

  return (
    <Button
      leftSection={<IconPlus size={18} />}
      onClick={start}
      loading={createConversation.isPending}
    >
      New chat
    </Button>
  )
}
