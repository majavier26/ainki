import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch, apiStream, ApiError } from '../../api/http'
import type { MessageRow, ThreadRow } from '../../api/schemas/conversation'
import { manualStream, sseEvent, streamOf } from '../../test/streams'
import { renderShellAt } from '../../test/renderShell'
import { ThreadView } from './ThreadView'

vi.mock('../../api/http', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/http')>()),
  apiFetch: vi.fn(),
  apiStream: vi.fn(),
}))

const CHAT_ID = '00000000-0000-4000-8000-00000000c001'
const PARTNER_ID = '00000000-0000-4000-8000-00000000d002'

const hola: MessageRow = {
  id: '00000000-0000-4000-8000-00000000d001',
  role: 'learner',
  body: 'Hola',
  created_at: '2026-12-16T09:00:00Z',
}

const reply: MessageRow = {
  id: PARTNER_ID,
  role: 'partner',
  body: '¡Hola! ¿Qué tal?',
  created_at: '2026-12-16T09:00:05Z',
}

const threadRow = (messages: MessageRow[], replying = false): ThreadRow => ({
  id: CHAT_ID,
  title: 'Hola',
  messages,
  senses: [],
  replying,
})

/** The thread the API holds, which the test changes as the server would */
let saved: ThreadRow

beforeEach(() => {
  saved = threadRow([])
  vi.mocked(apiFetch).mockReset()
  vi.mocked(apiStream).mockReset()
  vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) => {
    if (path === `/api/conversations/${CHAT_ID}`) return schema.parse(saved)
    if (path === '/api/conversations') return schema.parse([])
    throw new Error(`Unexpected call to ${path}`)
  })
})

const renderThread = () =>
  renderShellAt(`/chats/${CHAT_ID}`, undefined, {
    '/chats/$conversationId': () => <ThreadView conversationId={CHAT_ID} />,
  })

const type = async (text: string) => {
  fireEvent.change(await screen.findByRole('textbox', { name: 'Reply in Spanish' }), {
    target: { value: text },
  })
}

const sentIds = (): unknown[] =>
  vi.mocked(apiStream).mock.calls.map(([, json]) => (json as { id: string }).id)

describe('ThreadView', () => {
  it('shows my message at once, builds the reply piece by piece, then shows the saved one', async () => {
    const wire = manualStream()
    vi.mocked(apiStream).mockResolvedValue(wire.stream)
    renderThread()

    await type('Hola')
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    expect(await screen.findByText('Hola')).toBeInTheDocument()
    expect(screen.getByRole('status', { name: 'Claude is writing' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Reply in Spanish' })).toHaveValue('')

    act(() => wire.push(sseEvent('delta', '¡Hola! ')))
    expect(await screen.findByText('¡Hola!')).toBeInTheDocument()
    act(() => wire.push(sseEvent('delta', '¿Qué tal?')))
    expect(await screen.findByText('¡Hola! ¿Qué tal?')).toBeInTheDocument()

    const [, json] = vi.mocked(apiStream).mock.calls[0] ?? []
    saved = threadRow([{ ...hola, id: (json as { id: string }).id }, reply])
    act(() => {
      wire.push(sseEvent('done', { id: PARTNER_ID }))
      wire.end()
    })

    // The thread was refetched: the saved reply replaces the streaming bubble
    await waitFor(() => {
      expect(screen.getByText('¡Hola! ¿Qué tal?')).not.toHaveAttribute('aria-busy')
    })
    expect(
      vi.mocked(apiFetch).mock.calls.filter(([path]) => path === `/api/conversations/${CHAT_ID}`),
    ).toHaveLength(2)
    expect(screen.queryByRole('button', { name: 'Retry' })).not.toBeInTheDocument()
  })

  it('on error removes the bubble and shows Retry, which posts the same id', async () => {
    vi.mocked(apiStream).mockResolvedValueOnce(
      streamOf(
        sseEvent('delta', 'Me'),
        sseEvent('error', { detail: "Claude couldn't reply. Try again." }),
      ),
    )
    renderThread()

    await type('Hola')
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    // The server saved my message but no reply
    saved = threadRow([{ ...hola, id: String(sentIds()[0]) }])

    const retry = await screen.findByRole('button', { name: 'Retry' })
    expect(screen.getByRole('alert')).toHaveTextContent("Claude couldn't reply. Try again.")
    expect(screen.queryByText('Me')).not.toBeInTheDocument()
    expect(screen.queryByRole('status', { name: 'Claude is writing' })).not.toBeInTheDocument()

    vi.mocked(apiStream).mockResolvedValueOnce(streamOf(sseEvent('done', { id: PARTNER_ID })))
    fireEvent.click(retry)

    await waitFor(() => expect(apiStream).toHaveBeenCalledTimes(2))
    const [first, second] = sentIds()
    expect(second).toBe(first)
  })

  it('disables Send while a send is in flight', async () => {
    const wire = manualStream()
    vi.mocked(apiStream).mockResolvedValue(wire.stream)
    renderThread()

    await type('Hola')
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    await screen.findByText('Hola')
    await type('Otra vez')

    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    expect(apiStream).toHaveBeenCalledTimes(1)
  })

  it('gives the text back when the API refuses the send', async () => {
    vi.mocked(apiStream).mockRejectedValue(new ApiError(503, 'Chat is off'))
    renderThread()

    await type('Hola')
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Chat is off')
    expect(screen.getByRole('textbox', { name: 'Reply in Spanish' })).toHaveValue('Hola')
    expect(screen.queryByRole('button', { name: 'Retry' })).not.toBeInTheDocument()
  })

  it('shows dots and no Retry while a reply this tab did not start is being written', async () => {
    saved = threadRow([hola], true)
    renderThread()

    expect(await screen.findByRole('status', { name: 'Claude is writing' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Retry' })).not.toBeInTheDocument()
  })

  it('shows Retry after a reload when my message has no reply', async () => {
    saved = threadRow([hola])
    renderThread()

    expect(await screen.findByRole('button', { name: 'Retry' })).toBeInTheDocument()
  })
})
