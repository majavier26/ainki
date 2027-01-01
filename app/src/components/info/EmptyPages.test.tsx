import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'
import { CardsEmpty } from '../cards/CardsEmpty'
import { ChatsEmpty } from '../chats/ChatsEmpty'
import { NewsEmpty } from '../news/NewsEmpty'

describe("The tabs' empty states use their hero", () => {
  it('Chats: Talk in Spanish, with Start a chat off until Sprint 1', async () => {
    renderShellAt('/chats', undefined, { '/chats': ChatsEmpty })

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Talk in Spanish' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start a chat' })).toBeDisabled()
    expect(screen.getByText('Arrives in Sprint 1')).toBeInTheDocument()
  })

  it('News: Read today’s news, with nothing to start', async () => {
    renderShellAt('/news', undefined, { '/news': NewsEmpty })

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Read today’s news' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Spanish · no stories yet')).toBeInTheDocument()
    expect(screen.getByText('Arrives in Sprint 4')).toBeInTheDocument()
  })

  it('Cards: Review your cards, with Start off while nothing is due', async () => {
    renderShellAt('/cards', undefined, { '/cards': CardsEmpty })

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Review your cards' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Spanish · nothing due right now')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start' })).toBeDisabled()
  })
})
