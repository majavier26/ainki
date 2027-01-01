import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { toUserLanguage } from '../../api/adapters/language'
import { keys } from '../../api/keys'
import { COLOR_SCHEME_KEY } from '../../colorScheme'
import { userLanguageRows } from '../../test/fixtures'
import { renderShellAt, testQueryClient } from '../../test/renderShell'
import { ProfileView } from './ProfileView'

const renderProfile = () => {
  const queryClient = testQueryClient()
  queryClient.setQueryData(keys.userLanguages(), userLanguageRows.map(toUserLanguage))
  return renderShellAt('/profile', queryClient, { '/profile': ProfileView })
}

afterEach(() => {
  window.localStorage.clear()
  document.documentElement.removeAttribute('data-mantine-color-scheme')
})

describe('AppearancePanel', () => {
  it('starts on System, which follows the device', async () => {
    renderProfile()

    expect(await screen.findByRole('radio', { name: 'System' })).toBeChecked()
    expect(screen.getByText('Follows your device’s setting.')).toBeInTheDocument()
  })

  it('Dark applies at once and is remembered on this device', async () => {
    const view = renderProfile()

    fireEvent.click(await screen.findByRole('radio', { name: 'Dark' }))

    await waitFor(() =>
      expect(document.documentElement).toHaveAttribute('data-mantine-color-scheme', 'dark'),
    )
    expect(window.localStorage.getItem(COLOR_SCHEME_KEY)).toBe('dark')
    expect(screen.getByText('Always dark, whatever your device uses.')).toBeInTheDocument()

    // Opening the app again keeps the choice
    view.unmount()
    renderProfile()
    expect(await screen.findByRole('radio', { name: 'Dark' })).toBeChecked()
  })
})
