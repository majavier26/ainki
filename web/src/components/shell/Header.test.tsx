import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'

describe('Header', () => {
  it('shows the page title', async () => {
    renderShellAt('/news')
    expect(await screen.findByRole('heading', { name: 'Title of /news' })).toBeInTheDocument()
  })

  it('has a streak pill that links to /profile with an accessible name', async () => {
    renderShellAt('/')
    const pill = await screen.findByRole('link', { name: '0-day streak, 0 XP' })
    expect(pill).toHaveAttribute('href', '/profile')
  })
})
