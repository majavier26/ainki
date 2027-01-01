import { screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'
import { HomeView } from '../home/HomeView'

describe('HomeHeader', () => {
  it('is on Home: the language switcher, and the streak pill that opens Profile', async () => {
    renderShellAt('/', undefined, { '/': HomeView })

    expect(await screen.findByRole('button', { name: /Studying Spanish/ })).toBeInTheDocument()
    const pill = screen.getByRole('link', { name: '0-day streak, 0 XP' })
    expect(pill).toHaveAttribute('href', '/profile')
  })

  it.each(['/chats', '/news', '/cards'])('is not on %s', async (path) => {
    renderShellAt(path)

    await screen.findByText(`Page ${path}`)
    expect(screen.queryByRole('button', { name: /Studying/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /streak/ })).not.toBeInTheDocument()
  })

  it("puts the page's title in the browser tab", async () => {
    renderShellAt('/news')

    await waitFor(() => expect(document.title).toBe('Title of /news · Language app'))
  })
})
