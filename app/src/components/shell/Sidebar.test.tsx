import { act, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'
import { setViewport } from '../../test/viewport'

describe('Shell at the two sizes', () => {
  it('from 1024px: the sidebar with the switcher, the places and Profile, and no tab bar', async () => {
    setViewport('desktop')
    renderShellAt('/chats')

    const nav = await screen.findByRole('navigation', { name: 'Main' })
    expect(
      within(nav)
        .getAllByRole('link')
        .map((link) => link.textContent),
    ).toEqual(['Home', 'Chats', 'Practice', 'News', 'Cards'])
    expect(within(nav).getByRole('link', { name: 'Chats' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('button', { name: /Studying Spanish/ })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Profile' })).toHaveAttribute('href', '/profile')
    // One Main navigation: the sidebar's, not the tab bar's too
    expect(screen.getAllByRole('navigation', { name: 'Main' })).toHaveLength(1)
  })

  it('below 1024px: the tab bar, and no sidebar', async () => {
    renderShellAt('/chats')

    const nav = await screen.findByRole('navigation', { name: 'Main' })
    expect(within(nav).getAllByRole('link')).toHaveLength(5)
    expect(screen.queryByRole('link', { name: 'Profile' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Studying/ })).not.toBeInTheDocument()
  })

  it('keeps the page mounted when the window crosses 1024px', async () => {
    renderShellAt('/news')
    const page = await screen.findByText('Page /news')

    act(() => setViewport('desktop'))
    expect(await screen.findByRole('link', { name: 'Profile' })).toBeInTheDocument()
    // The same element: the page wasn't unmounted, so anything typed in it survives
    expect(screen.getByText('Page /news')).toBe(page)

    act(() => setViewport('phone'))
    expect(screen.queryByRole('link', { name: 'Profile' })).not.toBeInTheDocument()
    expect(screen.getByText('Page /news')).toBe(page)
  })
})
