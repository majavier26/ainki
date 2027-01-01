import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { toUserLanguage } from '../../api/adapters/language'
import { keys } from '../../api/keys'
import { userLanguageRows } from '../../test/fixtures'
import { renderShellAt, testQueryClient } from '../../test/renderShell'
import { ProfileView } from './ProfileView'

describe('ProfileView', () => {
  it('shows the header, my name, email, languages with levels, and Sign out', async () => {
    const queryClient = testQueryClient()
    queryClient.setQueryData(keys.userLanguages(), userLanguageRows.map(toUserLanguage))

    renderShellAt('/profile', queryClient, { '/profile': ProfileView })

    expect(await screen.findByRole('button', { name: /Studying Spanish/ })).toBeInTheDocument()
    expect(screen.getByText('Ian')).toBeInTheDocument()
    expect(screen.getByText('ian@example.com')).toBeInTheDocument()
    const languages = within(screen.getByRole('region', { name: 'Your languages' }))
    expect(languages.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'Spanish · currentA2',
      'TurkishA1',
    ])
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument()
  })
})
