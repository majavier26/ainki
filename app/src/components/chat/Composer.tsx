import { ActionIcon, Textarea } from '@mantine/core'
import { useMediaQuery } from '@mantine/hooks'
import { IconSend2 } from '@tabler/icons-react'
import { useState, type KeyboardEvent } from 'react'
import type { SendOutcome } from '../../api/queries/sendMessage'
import classes from './Chat.module.css'

type Props = {
  sending: boolean
  /** An error with nothing to retry, such as a refused send */
  error: string | null
  onSend: (body: string) => Promise<SendOutcome>
  lang: string
  /** For the placeholder: Reply in Spanish */
  languageName: string
}

const MAX_LENGTH = 4000

export const Composer = ({ sending, error, onSend, lang, languageName }: Props) => {
  const [text, setText] = useState('')
  // Enter sends with a mouse or trackpad. On a phone it adds a line, and the button sends
  const enterSends = useMediaQuery('(pointer: fine)') ?? false
  const empty = text.trim() === ''

  const submit = async () => {
    if (empty || sending) return
    const body = text
    setText('')
    // Refused before it was saved: give the text back. Otherwise Retry has it
    if ((await onSend(body)) === 'refused') setText((now) => (now === '' ? body : now))
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && enterSends && !event.nativeEvent.isComposing) {
      event.preventDefault()
      void submit()
    }
  }

  return (
    <>
      {error && (
        <p className={classes.composerError} role="alert">
          {error}
        </p>
      )}
      <form
        className={classes.composer}
        onSubmit={(event) => {
          event.preventDefault()
          void submit()
        }}
      >
        <Textarea
          className={classes.input}
          value={text}
          onChange={(event) => setText(event.currentTarget.value)}
          onKeyDown={onKeyDown}
          placeholder={`Reply in ${languageName}`}
          aria-label={`Reply in ${languageName}`}
          lang={lang}
          autosize
          minRows={1}
          maxRows={5}
          maxLength={MAX_LENGTH}
          radius="lg"
        />
        <ActionIcon
          type="submit"
          size={44}
          radius="xl"
          disabled={empty || sending}
          aria-label="Send"
        >
          <IconSend2 size={20} />
        </ActionIcon>
      </form>
    </>
  )
}
