import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { NoteTarget } from '../../domain/bubble'
import type { Thread } from '../../domain/conversation'
import type { Note } from '../../domain/note'
import { toNote } from '../adapters/note'
import { apiFetch } from '../http'
import { keys } from '../keys'
import { noteSchema } from '../schemas/note'

/** The thread with one meaning marked saved, so every bubble and row for it says Saved. */
const markSaved = (thread: Thread, senseId: number): Thread => {
  const sense = thread.senses.get(senseId)
  if (!sense || sense.saved) return thread
  return { ...thread, senses: new Map(thread.senses).set(senseId, { ...sense, saved: true }) }
}

/**
 * Saves a word from the open chat as a card. Saving twice is harmless: the API answers the note
 * that exists. On success the open thread's meaning turns Saved at once, without a refetch.
 * The callbacks live on the mutation, so they still run if the bubble closed mid-save.
 */
export const useCreateNote = (userLanguageId: string, conversationId: string) => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (target: NoteTarget): Promise<Note> =>
      toNote(
        await apiFetch('/api/notes', noteSchema, {
          method: 'POST',
          json: {
            sentence_id: target.sentenceId,
            lexeme_id: target.lexemeId,
            sense_id: target.senseId,
          },
        }),
      ),
    onSuccess: async (_note, target) => {
      const key = keys.thread(userLanguageId, conversationId)
      // A poll already on its way would bring back the thread from before the save
      await queryClient.cancelQueries({ queryKey: key, exact: true })
      queryClient.setQueryData<Thread>(key, (thread) =>
        thread ? markSaved(thread, target.senseId) : thread,
      )
      // A saved word adds two new cards. A repeat save (200) adds none, but the refetch is cheap
      void queryClient.invalidateQueries({ queryKey: keys.reviewSummary(userLanguageId) })
    },
  })
}
