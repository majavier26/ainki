import { createContext, useContext } from 'react'

/** Opens the one Add a language dialog, which the shell owns */
export const AddLanguageContext = createContext<(() => void) | null>(null)

export const useOpenAddLanguage = (): (() => void) => {
  const open = useContext(AddLanguageContext)
  if (!open) throw new Error('useOpenAddLanguage needs AddLanguageProvider above it')
  return open
}
