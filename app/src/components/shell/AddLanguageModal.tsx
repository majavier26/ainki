import { Center, Loader, Modal } from '@mantine/core'
import { Suspense } from 'react'
import { LanguageLevelForm } from '../languages/LanguageLevelForm'

type Props = {
  opened: boolean
  onClose: () => void
  /** Languages I already study: shown, but not pickable */
  takenCodes: readonly string[]
}

export const AddLanguageModal = ({ opened, onClose, takenCodes }: Props) => (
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
