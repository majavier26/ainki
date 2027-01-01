import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useRef, useState } from 'react'
import type { Message, Thread } from '../../domain/conversation'
import { newId } from '../../lib/newId'
import { ApiError, apiStream } from '../http'
import { keys } from '../keys'
import { readEvents, toReplyEvent } from '../sse'

/**
 * What a send ended in. `refused`: the API turned it down before the stream started, so nothing
 * was saved and the composer gets its text back. `failed`: it may have been saved, and Retry
 * resends it.
 */
export type SendOutcome = 'sent' | 'refused' | 'failed'

type SendState = {
  sending: boolean
  /** The reply so far. '' before its first piece (dots); null when there is no reply bubble */
  replyText: string | null
  error: string | null
}

const IDLE: SendState = { sending: false, replyText: null, error: null }

export const COULD_NOT_REACH = "Couldn't reach the server. Try again."
export const REPLY_STOPPED = 'The reply stopped. Try again.'

/**
 * Sends a message and streams Claude's reply. Only what isn't server state lives here: the reply
 * as it grows, whether a send is in flight, and the last error.
 */
export const useSendMessage = (userLanguageId: string, conversationId: string) => {
  const queryClient = useQueryClient()
  const [state, setState] = useState<SendState>(IDLE)
  // A ref, not state, so a double tap in one render can't start two sends
  const inFlight = useRef(false)
  const abort = useRef<AbortController | null>(null)

  useEffect(
    () => () => {
      // Leaving stops reading. The API still finishes and saves the reply (LOCAL-0606)
      abort.current?.abort()
    },
    [],
  )

  const run = useCallback(
    async (message: Pick<Message, 'id' | 'body'>, isRetry: boolean): Promise<SendOutcome> => {
      if (inFlight.current) return 'failed'
      inFlight.current = true
      const controller = new AbortController()
      abort.current = controller
      const threadKey = keys.thread(userLanguageId, conversationId)
      const settle = async () => {
        await Promise.all([
          queryClient.invalidateQueries({ queryKey: threadKey }),
          queryClient.invalidateQueries({
            queryKey: keys.conversations(userLanguageId),
            exact: true,
          }),
        ])
      }

      setState({ sending: true, replyText: '', error: null })
      if (!isRetry) {
        await queryClient.cancelQueries({ queryKey: threadKey })
        const mine: Message = {
          ...message,
          role: 'learner',
          sentAt: new Date(),
          gloss: { status: 'none' },
          correction: null,
        }
        queryClient.setQueryData(
          threadKey,
          (thread: Thread | undefined) =>
            thread && { ...thread, messages: [...thread.messages, mine] },
        )
      }

      try {
        let stream: ReadableStream<Uint8Array>
        try {
          stream = await apiStream(
            `/api/conversations/${conversationId}/messages`,
            { id: message.id, body: message.body },
            controller.signal,
          )
        } catch (error) {
          if (!(error instanceof ApiError)) throw error
          if (!isRetry) {
            queryClient.setQueryData(
              threadKey,
              (thread: Thread | undefined) =>
                thread && {
                  ...thread,
                  messages: thread.messages.filter((m) => m.id !== message.id),
                },
            )
          }
          setState({ ...IDLE, error: error.message })
          return 'refused'
        }

        for await (const raw of readEvents(stream)) {
          const event = toReplyEvent(raw)
          if (!event) continue
          switch (event.kind) {
            case 'delta':
              setState((s) => ({ ...s, replyText: (s.replyText ?? '') + event.text }))
              break
            case 'done':
              // Keep the bubble until the saved reply is in the cache, so nothing flickers
              await settle()
              setState(IDLE)
              return 'sent'
            case 'error':
              setState({ ...IDLE, error: event.detail })
              await settle()
              return 'failed'
          }
        }
        setState({ ...IDLE, error: REPLY_STOPPED })
        await settle()
        return 'failed'
      } catch (error) {
        if (controller.signal.aborted) return 'failed'
        // fetch throws a TypeError when the network fails; anything else is an event the
        // schemas rejected. Either way the reply may still be written on the server, and the
        // refetch shows `replying` if it is
        setState({ ...IDLE, error: error instanceof TypeError ? COULD_NOT_REACH : REPLY_STOPPED })
        await settle()
        return 'failed'
      } finally {
        inFlight.current = false
        if (abort.current === controller) abort.current = null
      }
    },
    [conversationId, queryClient, userLanguageId],
  )

  /** Sends a new message. Its id is made here, once, and Retry resends it. */
  const send = useCallback(
    (body: string): Promise<SendOutcome> => run({ id: newId(), body }, false),
    [run],
  )

  /** Resends my last message, with the same id, so it's never saved twice. */
  const retry = useCallback((message: Message): Promise<SendOutcome> => run(message, true), [run])

  return { ...state, send, retry }
}
