import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import { type ConversationSummary, hasPendingGloss, type Thread } from '../../domain/conversation'
import { toConversationSummary, toThread } from '../adapters/conversation'
import { apiFetch } from '../http'
import { keys } from '../keys'
import { conversationSummarySchema, threadSchema } from '../schemas/conversation'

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

/**
 * How often an open thread checks back while a reply it didn't start is being written, or a
 * reply is being glossed (S1-02)
 */
export const REPLYING_POLL_MS = 1500

/** Poll only while something is still on its way, so polling stops on its own. */
export const threadPollInterval = (thread: Thread | undefined): number | false =>
  thread && (thread.replying || hasPendingGloss(thread)) ? REPLYING_POLL_MS : false

/** One chat with its messages. Reading it never calls Claude. */
export const threadQuery = (userLanguageId: string, conversationId: string) =>
  queryOptions({
    queryKey: keys.thread(userLanguageId, conversationId),
    queryFn: async ({ signal }): Promise<Thread> =>
      toThread(await apiFetch(`/api/conversations/${conversationId}`, threadSchema, { signal })),
    refetchInterval: (query) => threadPollInterval(query.state.data),
  })
