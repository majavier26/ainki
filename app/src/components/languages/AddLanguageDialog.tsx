import { Center, Loader } from '@mantine/core'
import { Suspense } from 'react'
import { ResponsiveDialog } from '../dialog/ResponsiveDialog'
import { LanguageLevelForm } from './LanguageLevelForm'

type Props = {
  opened: boolean
  onClose: () => void
  /** Languages I already study: shown, but not pickable */
  takenCodes: readonly string[]
}

/** Add a language: pick one and my level. AddLanguageProvider renders the only one. */
export const AddLanguageDialog = ({ opened, onClose, takenCodes }: Props) => (
  <ResponsiveDialog opened={opened} onClose={onClose} title="Add a language">
    <Suspense
      fallback={
        <Center py="lg">
          <Loader />
        </Center>
      }
    >
      <LanguageLevelForm
        takenCodes={takenCodes}
        submitLabel="Add language"
        onAdded={onClose}
        onCancel={onClose}
      />
    </Suspense>
  </ResponsiveDialog>
)
