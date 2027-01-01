import { useDisclosure } from '@mantine/hooks'
import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { userLanguagesQuery } from '../../api/queries/languages'
import { AddLanguageDialog } from './AddLanguageDialog'
import { AddLanguageContext } from './addLanguageContext'

/**
 * Holds the single Add a language dialog. Both language switchers (Home's header below 1024px,
 * the sidebar from 1024px) and Profile open this one, so it stays open, with what's picked in
 * it, when the window crosses 1024px and the switcher that opened it goes away.
 */
export const AddLanguageProvider = ({ children }: { children: ReactNode }) => {
  const [opened, dialog] = useDisclosure(false)
  // My languages are shown but not pickable; fetched only once the dialog opens
  const userLanguages = useQuery({ ...userLanguagesQuery, enabled: opened })

  return (
    <AddLanguageContext.Provider value={dialog.open}>
      {children}
      <AddLanguageDialog
        opened={opened}
        onClose={dialog.close}
        takenCodes={userLanguages.data?.map((language): string => language.code) ?? []}
      />
    </AddLanguageContext.Provider>
  )
}
