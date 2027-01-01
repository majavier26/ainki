import { MantineProvider } from '@mantine/core'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch } from '../../api/http'
import type { MessageRow, ThreadRow } from '../../api/schemas/conversation'
import { learner, YO_QUIERO, yoQuieroCorrection, yoQuieroItems } from '../../test/corrections'
import { renderShellAt } from '../../test/renderShell'
import { ExplainMistakeDialog } from './ExplainMistakeDialog'
import { ThreadView } from './ThreadView'

vi.mock('../../api/http', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/http')>()),
  apiFetch: vi.fn(),
  apiStream: vi.fn(),
}))

const renderDialog = (message = learner(yoQuieroCorrection())) =>
  render(
    <MantineProvider>
      <ExplainMistakeDialog message={message} lang="es" onClose={() => {}} />
    </MantineProvider>,
  )

describe('ExplainMistakeDialog', () => {
  it('marks que visito in what I wrote and bolds visitar in the better version', async () => {
    renderDialog()

    const original = await screen.findByTestId('original')
    expect(original).toHaveTextContent(YO_QUIERO)
    const marks = [...original.querySelectorAll('mark')].map((mark) => mark.textContent)
    expect(marks).toEqual(['Yo', 'que visito'])
    const better = screen.getByTestId('better')
    expect(better).toHaveTextContent('Quiero visitar Kioto y Tokio.')
    expect([...better.querySelectorAll('strong')].map((b) => b.textContent)).toEqual(['visitar'])
  })

  it('lists every item with its change, topic, rule and note', async () => {
    renderDialog()

    const rows = within(await screen.findByRole('list')).getAllByRole('listitem')
    expect(rows).toHaveLength(2)
    expect(rows[0]).toHaveTextContent('remove Yo')
    expect(rows[1]).toHaveTextContent('que visito → visitar')
    for (const [index, item] of yoQuieroItems.entries()) {
      expect(rows[index]).toHaveTextContent(item.note)
      expect(rows[index]).toHaveTextContent(`${item.topic} · ${item.rule}`)
    }
  })

  it('reads add for a missing word, and marks where it goes', async () => {
    renderDialog(
      learner(
        {
          better: 'Quiero ir mañana.',
          explained: false,
          items: [
            {
              operation: 'missing',
              start: 9,
              end: 9,
              betterStart: 10,
              betterEnd: 16,
              original: '',
              replacement: 'mañana',
              mistakeType: 'spelling',
              topic: null,
              rule: null,
              note: 'Say when.',
            },
          ],
        },
        'Quiero ir.',
      ),
    )

    const row = within(await screen.findByRole('list')).getByRole('listitem')
    expect(row).toHaveTextContent('add mañana')
    expect(within(row).getByText('add').tagName).toBe('STRONG')
    expect(screen.getByRole('img', { name: 'missing word' })).toBeInTheDocument()
  })
})

describe('Explain my mistake in the thread', () => {
  const CHAT_ID = '00000000-0000-4000-8000-00000000c001'
  const MESSAGE_ID = '00000000-0000-4000-8000-00000000e001'
  const EXPLAINED = `/api/messages/${MESSAGE_ID}/correction/explained`

  const corrected: MessageRow = {
    id: MESSAGE_ID,
    role: 'learner',
    body: YO_QUIERO,
    created_at: '2027-01-01T09:00:00Z',
    correction: {
      better: 'Quiero visitar Kioto y Tokio.',
      explained: false,
      items: yoQuieroItems.map((item) => ({
        operation: item.operation,
        start: item.start,
        end: item.end,
        better_start: item.betterStart,
        better_end: item.betterEnd,
        original: item.original,
        replacement: item.replacement,
        mistake_type: item.mistakeType,
        topic: item.topic ?? undefined,
        rule: item.rule ?? undefined,
        note: item.note,
      })),
    },
  }
  const saved: ThreadRow = {
    id: CHAT_ID,
    title: 'Yo quiero',
    messages: [corrected],
    senses: [],
    replying: false,
  }

  beforeEach(() => {
    vi.mocked(apiFetch).mockReset()
    vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) => {
      if (path === `/api/conversations/${CHAT_ID}`) return schema.parse(saved)
      if (path === '/api/conversations') return schema.parse([])
      if (path === EXPLAINED) return undefined
      throw new Error(`Unexpected call to ${path}`)
    })
  })

  const explainedPosts = () => vi.mocked(apiFetch).mock.calls.filter(([path]) => path === EXPLAINED)

  it('posts explained the first time it opens, and not the second', async () => {
    renderShellAt(`/chats/${CHAT_ID}`, undefined, {
      '/chats/$conversationId': () => <ThreadView conversationId={CHAT_ID} />,
    })

    fireEvent.click(await screen.findByRole('button', { name: 'Explain my mistake' }))
    expect(await screen.findByRole('dialog', { name: 'Explain my mistake' })).toBeInTheDocument()
    await waitFor(() => expect(explainedPosts()).toHaveLength(1))
    expect(explainedPosts()[0]?.[2]).toMatchObject({ method: 'POST' })

    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: 'Explain my mistake' }))
    expect(await screen.findByRole('dialog', { name: 'Explain my mistake' })).toBeInTheDocument()

    expect(explainedPosts()).toHaveLength(1)
    // The cache was updated in place: the thread wasn't fetched again
    expect(
      vi.mocked(apiFetch).mock.calls.filter(([path]) => path === `/api/conversations/${CHAT_ID}`),
    ).toHaveLength(1)
  })
})
