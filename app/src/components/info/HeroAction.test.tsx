import { MantineProvider } from '@mantine/core'
import { IconMessageCircle } from '@tabler/icons-react'
import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { theme } from '../../theme'
import { HeroAction } from './HeroAction'

const renderHero = (ui: React.ReactElement) =>
  render(
    <MantineProvider theme={theme} env="test">
      {ui}
    </MantineProvider>,
  )

describe('HeroAction', () => {
  it('shows the title, its line, and Start with its XP', () => {
    const onClick = vi.fn()
    renderHero(
      <HeroAction
        title="Talk in Spanish"
        line="Chat about anything."
        tone="chats"
        icon={IconMessageCircle}
        start={{ kind: 'button', label: 'Start a chat', xp: 5, onClick }}
      />,
    )

    expect(screen.getByRole('heading', { level: 1, name: 'Talk in Spanish' })).toBeInTheDocument()
    expect(screen.getByText('Chat about anything.')).toBeInTheDocument()
    const start = screen.getByRole('button', { name: 'Start a chat · +5 XP' })
    fireEvent.click(start)
    expect(onClick).toHaveBeenCalledOnce()
  })

  it('draws no button when there is nothing to start', () => {
    renderHero(
      <HeroAction
        title="Read today’s news"
        line="Spanish · you’re up to date"
        tone="news"
        icon={IconMessageCircle}
      />,
    )

    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    expect(screen.queryByRole('link')).not.toBeInTheDocument()
  })
})
