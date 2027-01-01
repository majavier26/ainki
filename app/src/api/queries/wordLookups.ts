import { useMutation } from '@tanstack/react-query'
import { z } from 'zod'
import type { Lookup } from '../../domain/bubble'
import { apiFetch } from '../http'

/**
 * Logs a word I looked up in a bubble. Fire-and-forget: it never retries, and a failure only
 * reaches the console, so it can't get in the way of reading.
 */
export const useLogWordLookup = () => {
  const { mutate } = useMutation({
    mutationFn: (lookup: Lookup) =>
      apiFetch('/api/word-lookups', z.undefined(), {
        method: 'POST',
        json: {
          sentence_id: lookup.sentenceId,
          segment: lookup.segment,
          lexeme_id: lookup.lexemeId,
        },
      }),
    retry: 0,
    onError: (error) => console.error('Could not log the word lookup', error),
  })
  return mutate
}
