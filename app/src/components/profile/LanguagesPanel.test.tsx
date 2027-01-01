import { fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { toLanguage, toUserLanguage } from '../../api/adapters/language'
import { keys } from '../../api/keys'
import { userLanguageRows } from '../../test/fixtures'
import { renderShellAt, testQueryClient } from '../../test/renderShell'
import { ProfileView } from './ProfileView'

const seeded = [
  { code: 'es', name: 'Spanish', latin_script: true, direction: 'ltr' as const },
  { code: 'tr', name: 'Turkish', latin_script: true, direction: 'ltr' as const },
  { code: 'ja', name: 'Japanese', latin_script: false, direction: 'ltr' as const },
]

describe('LanguagesPanel', () => {
  it('Add any language opens the Add a language dialog, with my languages not pickable', async () => {
    const queryClient = testQueryClient()
    queryClient.setQueryData(keys.userLanguages(), userLanguageRows.map(toUserLanguage))
    queryClient.setQueryData(keys.languages(), seeded.map(toLanguage))
    renderShellAt('/profile', queryClient, { '/profile': ProfileView })

    fireEvent.click(await screen.findByRole('button', { name: 'Add any language' }))

    const dialog = await screen.findByRole('dialog', { name: 'Add a language' })
    expect(within(dialog).getByRole('radio', { name: 'Japanese' })).toBeEnabled()
    expect(within(dialog).getByRole('radio', { name: 'Spanish' })).toBeDisabled()
  })
})
