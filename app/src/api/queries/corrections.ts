import { useMutation, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import type { Message, Thread } from '../../domain/conversation'
import { apiFetch } from '../http'
import { keys } from '../keys'

const markedExplained = (message: Message, messageId: string): Message =>
  message.role === 'learner' && message.id === messageId && message.correction
    ? { ...message, correction: { ...message.correction, explained: true } }
    : message

/**
 * Records the first time I open Explain my mistake for a message (S1-04). The cached thread says
 * explained at once, without a refetch, so opening it again posts nothing. A failure only reaches
 * the console: it mustn't get in the way of reading.
 */
export const useMarkExplained = (userLanguageId: string, conversationId: string) => {
  const queryClient = useQueryClient()
  const { mutate } = useMutation({
    mutationFn: (messageId: string) =>
      apiFetch(`/api/messages/${messageId}/correction/explained`, z.undefined(), {
        method: 'POST',
        json: {},
      }),
    onMutate: (messageId) => {
      queryClient.setQueryData(
        keys.thread(userLanguageId, conversationId),
        (thread: Thread | undefined) =>
          thread && {
            ...thread,
            messages: thread.messages.map((message): Message =>
              markedExplained(message, messageId),
            ),
          },
      )
    },
    retry: 0,
    onError: (error) => console.error('Could not record Explain my mistake', error),
  })
  return mutate
}
