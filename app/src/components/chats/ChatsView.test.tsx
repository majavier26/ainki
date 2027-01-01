import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch } from '../../api/http'
import type { ConversationSummaryRow } from '../../api/schemas/conversation'
import { renderShellAt } from '../../test/renderShell'
import { ChatsView } from './ChatsView'

vi.mock('../../api/http', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/http')>()),
  apiFetch: vi.fn(),
}))

const OLDER_ID = '00000000-0000-4000-8000-00000000c001'
const NEWER_ID = '00000000-0000-4000-8000-00000000c002'
const CREATED_ID = '00000000-0000-4000-8000-00000000c003'

const newer: ConversationSummaryRow = {
  id: NEWER_ID,
  title: 'Mi fin de semana',
  updated_at: '2026-12-16T09:05:00Z',
  last_message: {
    role: 'partner',
    body: '¡Qué bien! ¿Y qué hiciste el domingo?',
    created_at: '2026-12-16T09:05:00Z',
  },
}

const older: ConversationSummaryRow = {
  id: OLDER_ID,
  title: 'Recetas',
  updated_at: '2026-12-01T18:00:00Z',
  last_message: { role: 'learner', body: 'Me gusta cocinar', created_at: '2026-12-01T18:00:00Z' },
}

const created: ConversationSummaryRow = {
  id: CREATED_ID,
  title: 'New chat',
  updated_at: '2026-12-16T10:00:00Z',
}

const respondWith = (list: ConversationSummaryRow[]) => {
  vi.mocked(apiFetch).mockImplementation(
    async (path: string, schema: z.ZodType, init?: { method?: string }) => {
      if (path === '/api/conversations' && init?.method === 'POST') return schema.parse(created)
      if (path === '/api/conversations') return schema.parse(list)
      throw new Error(`Unexpected call to ${path}`)
    },
  )
}

const renderChats = () => renderShellAt('/chats', undefined, { '/chats': ChatsView })

describe('ChatsView', () => {
  beforeEach(() => {
    vi.mocked(apiFetch).mockReset()
  })

  it('opens with the hero: Talk in Spanish and Start a chat', async () => {
    respondWith([])
    renderChats()

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Talk in Spanish' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start a chat' })).toBeEnabled()
  })

  it('Recent lists the chats in the order given, each with its last message', async () => {
    respondWith([newer, older])
    renderChats()

    const recent = await screen.findByRole('region', { name: 'Recent' })
    const list = within(recent).getByRole('list')
    const rows = within(list).getAllByRole('link')
    expect(rows.map((row) => row.getAttribute('href'))).toEqual([
      `/chats/${NEWER_ID}`,
      `/chats/${OLDER_ID}`,
    ])
    const [first, second] = rows
    if (!first || !second) throw new Error('expected two rows')
    expect(within(first).getByText('Mi fin de semana')).toBeInTheDocument()
    expect(within(first).getByText('¡Qué bien! ¿Y qué hiciste el domingo?')).toBeInTheDocument()
    expect(within(second).getByText('You: Me gusta cocinar')).toBeInTheDocument()
  })

  it('with no chats, Recent says where they will show, and there is no second button', async () => {
    respondWith([])
    renderChats()

    const recent = await screen.findByRole('region', { name: 'Recent' })
    expect(within(recent).getByText('Your chats will show here.')).toBeInTheDocument()
    expect(within(recent).queryByRole('list')).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /Start a chat/ })).toHaveLength(1)
  })

  it('Start a chat posts, opens the new chat and puts it at the top of Recent', async () => {
    respondWith([older])
    const { router } = renderChats()

    fireEvent.click(await screen.findByRole('button', { name: 'Start a chat' }))

    expect(await screen.findByText(`Thread ${CREATED_ID}`)).toBeInTheDocument()
    expect(apiFetch).toHaveBeenCalledWith('/api/conversations', expect.anything(), {
      method: 'POST',
      json: {},
    })

    await router.navigate({ to: '/chats' })
    const list = within(await screen.findByRole('region', { name: 'Recent' })).getByRole('list')
    await waitFor(() => {
      expect(
        within(list)
          .getAllByRole('link')
          .map((row) => row.getAttribute('href')),
      ).toEqual([`/chats/${CREATED_ID}`, `/chats/${OLDER_ID}`])
    })
  })
})
