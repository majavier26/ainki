import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import type { ConversationSummary } from '../../domain/conversation'
import { toConversationSummary } from '../adapters/conversation'
import { apiFetch } from '../http'
import { keys } from '../keys'
import { conversationSummarySchema } from '../schemas/conversation'

/** The current language's chats, most recently active first. */
export const conversationsQuery = (userLanguageId: string) =>
  queryOptions({
    queryKey: keys.conversations(userLanguageId),
    queryFn: async ({ signal }): Promise<ConversationSummary[]> =>
      (await apiFetch('/api/conversations', z.array(conversationSummarySchema), { signal })).map(
        (row): ConversationSummary => toConversationSummary(row),
      ),
  })

/** Starts an empty chat in the current language and puts it at the top of the cached list. */
export const useCreateConversation = (userLanguageId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (): Promise<ConversationSummary> =>
      toConversationSummary(
        await apiFetch('/api/conversations', conversationSummarySchema, {
          method: 'POST',
          json: {},
        }),
      ),
    onSuccess: (created) => {
      queryClient.setQueryData(
        keys.conversations(userLanguageId),
        (list: ConversationSummary[] | undefined) => [created, ...(list ?? [])],
      )
    },
  })
}
