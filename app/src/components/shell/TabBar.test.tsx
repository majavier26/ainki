import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'
import { TabBadge } from './TabBadge'

describe('TabBar', () => {
  it('renders five links, and the current one has aria-current', async () => {
    renderShellAt('/chats')
    await screen.findByText('Page /chats')

    const nav = screen.getByRole('navigation', { name: 'Main' })
    const links = within(nav).getAllByRole('link')
    expect(links.map((link) => link.textContent)).toEqual([
      'Home',
      'Chats',
      'Practice',
      'News',
      'Cards',
    ])
    expect(within(nav).getByRole('link', { name: 'Chats' })).toHaveAttribute('aria-current', 'page')
    expect(within(nav).getByRole('link', { name: 'Home' })).not.toHaveAttribute('aria-current')
  })

  it('hides itself and the header on a full-screen route', async () => {
    renderShellAt('/full')
    await screen.findByText('Full-screen page')

    expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument()
    expect(screen.queryByRole('heading', { level: 1 })).not.toBeInTheDocument()
  })
})

describe('TabBadge', () => {
  it('is hidden at 0', () => {
    const { container } = render(<TabBadge count={0} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('shows the count', () => {
    render(<TabBadge count={3} />)
    expect(screen.getByText('3')).toBeInTheDocument()
  })

  it('shows 99+ above 99', () => {
    render(<TabBadge count={100} />)
    expect(screen.getByText('99+')).toBeInTheDocument()
  })
})
