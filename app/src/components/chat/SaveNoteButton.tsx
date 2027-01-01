import { Button } from '@mantine/core'
import { IconCheck, IconPlus } from '@tabler/icons-react'
import { useCreateNote } from '../../api/queries/notes'
import type { NoteTarget } from '../../domain/bubble'
import classes from './SaveNoteButton.module.css'

type Props = {
  target: NoteTarget
  /** I already have a card for this word and meaning */
  saved: boolean
  /** Add to cards in a bubble, Save in the New words column */
  label: string
  userLanguageId: string
  conversationId: string
}

/**
 * Saves a word and its meaning as a card: the bubble's Add to cards and the New words column's
 * Save. Saved once the thread says so, or once this button's own save went through.
 */
export const SaveNoteButton = ({ target, saved, label, userLanguageId, conversationId }: Props) => {
  const create = useCreateNote(userLanguageId, conversationId)
  const done = saved || create.isSuccess
  return (
    <div className={classes.save}>
      <Button
        variant="light"
        size="compact-sm"
        leftSection={done ? <IconCheck size={14} /> : <IconPlus size={14} />}
        disabled={done || create.isPending}
        aria-pressed={done}
        onClick={() => create.mutate(target)}
      >
        {done ? 'Saved' : create.isPending ? 'Saving…' : label}
      </Button>
      {create.isError && (
        <p className={classes.error} role="alert">
          Couldn&apos;t save. Try again.
        </p>
      )}
    </div>
  )
}
