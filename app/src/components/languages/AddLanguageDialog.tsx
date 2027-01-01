import { Center, Loader, Modal } from '@mantine/core'
import { Suspense } from 'react'
import { LanguageLevelForm } from './LanguageLevelForm'

type Props = {
  opened: boolean
  onClose: () => void
  /** Languages I already study: shown, but not pickable */
  takenCodes: readonly string[]
}

/**
 * Add a language: pick one and my level. Opened from the end of the language menu and from
 * Profile. A centred dialog for now; S0.5-02 makes it a bottom sheet on the phone.
 */
export const AddLanguageDialog = ({ opened, onClose, takenCodes }: Props) => (
  <Modal opened={opened} onClose={onClose} title="Add a language" centered>
    <Suspense
      fallback={
        <Center py="lg">
          <Loader />
        </Center>
      }
    >
      <LanguageLevelForm takenCodes={takenCodes} submitLabel="Add language" onAdded={onClose} />
    </Suspense>
  </Modal>
)
