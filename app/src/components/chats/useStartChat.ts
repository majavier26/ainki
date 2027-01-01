import { useNavigate } from '@tanstack/react-router'
import { useCreateConversation } from '../../api/queries/conversations'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'

/** Starts an empty chat in the current language, then opens it. */
export const useStartChat = () => {
  const { id: userLanguageId } = useCurrentLanguage()
  const createConversation = useCreateConversation(userLanguageId)
  const navigate = useNavigate()

  const start = () => {
    if (createConversation.isPending) return
    createConversation.mutate(undefined, {
      onSuccess: (created) =>
        navigate({ to: '/chats/$conversationId', params: { conversationId: created.id } }),
    })
  }

  return { start, starting: createConversation.isPending }
}
