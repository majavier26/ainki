import { MantineProvider } from '@mantine/core'
import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { toUserLanguage } from '../../api/adapters/language'
import { keys } from '../../api/keys'
import { userLanguageRows } from '../../test/fixtures'
import { testQueryClient } from '../../test/renderShell'
import { theme } from '../../theme'
import { ProfileView } from './ProfileView'

describe('ProfileView', () => {
  it('shows my name, email, languages with levels, and Sign out', () => {
    const queryClient = testQueryClient()
    queryClient.setQueryData(keys.userLanguages(), userLanguageRows.map(toUserLanguage))

    render(
      <MantineProvider theme={theme} env="test">
        <QueryClientProvider client={queryClient}>
          <ProfileView />
        </QueryClientProvider>
      </MantineProvider>,
    )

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
