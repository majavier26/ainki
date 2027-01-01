import { Alert, Button, Chip, Group, SegmentedControl, Stack, Text } from '@mantine/core'
import { useSuspenseQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { languagesQuery, useAddLanguage } from '../../api/queries/languages'
import { CEFR_LEVELS, isCefr, type Cefr } from '../../domain/user'
import { DialogActions } from '../dialog/ResponsiveDialog'

type Props = {
  /** Languages I already study: shown, but not pickable */
  takenCodes: readonly string[]
  submitLabel: string
  onAdded: () => void
  /** In a dialog: adds a Cancel button next to the main one */
  onCancel?: () => void
}

/** Pick a language and a level. Used by Welcome and by the Add a language dialog. */
export const LanguageLevelForm = ({ takenCodes, submitLabel, onAdded, onCancel }: Props) => {
  const { data: languages } = useSuspenseQuery(languagesQuery)
  const addLanguage = useAddLanguage()
  const [code, setCode] = useState('')
  const [level, setLevel] = useState<Cefr>('A2')

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (code === '') return
    addLanguage.mutate({ code, level }, { onSuccess: onAdded })
  }

  return (
    <form onSubmit={onSubmit}>
      <Stack gap="lg">
        <Stack gap="xs">
          <Text fw={600} id="language-label">
            Language
          </Text>
          <Chip.Group multiple={false} value={code} onChange={setCode}>
            <Group gap="xs" role="radiogroup" aria-labelledby="language-label">
              {languages.map((language) => (
                <Chip
                  key={language.code}
                  value={language.code}
                  disabled={takenCodes.includes(language.code)}
                >
                  {language.name}
                </Chip>
              ))}
            </Group>
          </Chip.Group>
        </Stack>
        <Stack gap="xs">
          <Text fw={600} id="level-label">
            Level
          </Text>
          <SegmentedControl
            aria-labelledby="level-label"
            data={[...CEFR_LEVELS]}
            value={level}
            onChange={(value) => {
              if (isCefr(value)) setLevel(value)
            }}
            fullWidth
          />
        </Stack>
        {addLanguage.isError && (
          <Alert color="red" variant="light" role="alert">
            Couldn't add that language. Try again.
          </Alert>
        )}
        {onCancel ? (
          <DialogActions>
            <Button variant="default" onClick={onCancel}>
              Cancel
            </Button>
            <Button type="submit" disabled={code === ''} loading={addLanguage.isPending}>
              {submitLabel}
            </Button>
          </DialogActions>
        ) : (
          <Button type="submit" size="md" disabled={code === ''} loading={addLanguage.isPending}>
            {submitLabel}
          </Button>
        )}
      </Stack>
    </form>
  )
}
