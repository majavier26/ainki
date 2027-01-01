import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { toLanguage, toUserLanguage } from '../../api/adapters/language'
import { keys } from '../../api/keys'
import { userLanguageRows } from '../../test/fixtures'
import { renderShellAt, testQueryClient } from '../../test/renderShell'
import { setViewport } from '../../test/viewport'
import { HomeView } from '../home/HomeView'

const seeded = [
  { code: 'es', name: 'Spanish', latin_script: true, direction: 'ltr' as const },
  { code: 'ja', name: 'Japanese', latin_script: false, direction: 'ltr' as const },
]

const renderHome = () => {
  const queryClient = testQueryClient()
  queryClient.setQueryData(keys.userLanguages(), userLanguageRows.map(toUserLanguage))
  queryClient.setQueryData(keys.languages(), seeded.map(toLanguage))
  return renderShellAt('/', queryClient, { '/': HomeView })
}

/** Opens it from a switcher: the first one, or the last (the sidebar's, once on desktop) */
const openAddLanguage = async (which: 'first' | 'last' = 'first') => {
  const switchers = await screen.findAllByRole('button', { name: /Studying Spanish/ })
  const switcher = which === 'first' ? switchers.at(0) : switchers.at(-1)
  if (!switcher) throw new Error('No language switcher')
  fireEvent.click(switcher)
  fireEvent.click(await screen.findByRole('menuitem', { name: 'Add a language' }))
  return screen.findByRole('dialog', { name: 'Add a language' })
}

describe('ResponsiveDialog', () => {
  it('keeps the dialog open, with what I picked, when the window crosses 1024px', async () => {
    renderHome()
    const dialog = await openAddLanguage()
    fireEvent.click(within(dialog).getByRole('radio', { name: 'Japanese' }))

    // Home's header switcher goes away and the sidebar's appears; the dialog stays
    act(() => setViewport('desktop'))
    expect(await screen.findByRole('navigation', { name: 'Main' })).toBeInTheDocument()
    const after = screen.getByRole('dialog', { name: 'Add a language' })
    expect(after).toBe(dialog)
    expect(within(after).getByRole('radio', { name: 'Japanese' })).toBeChecked()
  })

  it('Cancel closes it', async () => {
    renderHome()
    const dialog = await openAddLanguage()

    fireEvent.click(within(dialog).getByRole('button', { name: 'Cancel' }))

    await waitFor(() =>
      expect(screen.queryByRole('dialog', { name: 'Add a language' })).not.toBeInTheDocument(),
    )
  })

  it('opens from the sidebar switcher on desktop too', async () => {
    setViewport('desktop')
    renderHome()

    // jsdom has no CSS, so Home's header (hidden from 1024px) is still in the DOM: use the
    // sidebar's switcher, which comes last
    const dialog = await openAddLanguage('last')

    expect(within(dialog).getByRole('radio', { name: 'Spanish' })).toBeDisabled()
  })
})
