import { act, fireEvent, screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch } from '../../api/http'
import type { MessageRow, ThreadRow } from '../../api/schemas/conversation'
import { renderShellAt } from '../../test/renderShell'
import { setViewport } from '../../test/viewport'
import { ThreadView } from './ThreadView'

vi.mock('../../api/http', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/http')>()),
  apiFetch: vi.fn(),
}))

const CHAT_ID = '00000000-0000-4000-8000-00000000c001'
const SENTENCE_ID = 101

const reply: MessageRow = {
  id: '00000000-0000-4000-8000-00000000d002',
  role: 'partner',
  body: 'En abril florecen los cerezos.',
  created_at: '2026-12-16T09:00:05Z',
}

const glossed: MessageRow = {
  ...reply,
  gloss_status: 'done',
  sentences: [
    {
      id: SENTENCE_ID,
      language_code: 'es',
      text: 'En abril florecen los cerezos.',
      translation: 'In April the cherry trees bloom.',
      position: 0,
      segments: [
        { id: 's1', gloss: 'in', feats: {}, words: [{ start: 0, end: 2, gloss: 'in', feats: {} }] },
      ],
    },
  ],
  new_terms: [
    { lexeme: 1, sense: 11, sentence: SENTENCE_ID, lemma: 'florecer', gloss: 'bloom' },
    {
      lexeme: 2,
      sense: 21,
      sentence: SENTENCE_ID,
      lemma: 'cerezo',
      hint: 'el',
      gloss: 'cherry tree',
    },
  ],
}

const respondWith = (messages: MessageRow[]) => {
  const thread: ThreadRow = {
    id: CHAT_ID,
    title: 'Planning a trip',
    messages,
    senses: [],
    replying: false,
  }
  vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) => {
    if (path === `/api/conversations/${CHAT_ID}`) return schema.parse(thread)
    throw new Error(`Unexpected call to ${path}`)
  })
}

const renderThread = () =>
  renderShellAt(`/chats/${CHAT_ID}`, undefined, {
    '/chats/$conversationId': () => <ThreadView conversationId={CHAT_ID} />,
  })

describe('The chat at the two sizes', () => {
  beforeEach(() => {
    vi.mocked(apiFetch).mockReset()
    respondWith([reply])
  })

  it('on the phone: full screen, with no tab bar, no sidebar and no right column', async () => {
    renderThread()

    await screen.findByRole('heading', { level: 1, name: 'Planning a trip' })
    expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument()
    expect(screen.queryByRole('complementary', { name: 'Details' })).not.toBeInTheDocument()
  })

  it('from 1024px: the sidebar stays, and the header names the chat and the language', async () => {
    setViewport('desktop')
    renderThread()

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Planning a trip' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Chat · Spanish')).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: 'Main' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Profile' })).toBeInTheDocument()
  })

  it('keeps a half-typed reply when the window crosses 1024px', async () => {
    renderThread()
    const box = await screen.findByRole('textbox', { name: 'Reply in Spanish' })
    fireEvent.change(box, { target: { value: 'Quiero ir a' } })

    act(() => setViewport('desktop'))

    expect(await screen.findByRole('navigation', { name: 'Main' })).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Reply in Spanish' })).toHaveValue('Quiero ir a')
  })

  it('the right column says where new words will show before any reply is glossed', async () => {
    setViewport('desktop')
    renderThread()

    const column = await screen.findByRole('complementary', { name: 'Details' })
    expect(
      within(column).getByText('Words you meet for the first time show here.'),
    ).toBeInTheDocument()
  })

  it('the right column lists the new words, each with its noun class and gloss', async () => {
    respondWith([glossed])
    setViewport('desktop')
    renderThread()

    const column = await screen.findByRole('complementary', { name: 'Details' })
    const [first, second] = within(column).getAllByRole('listitem')
    if (!first || !second) throw new Error('expected two words')
    expect(within(first).getByText('florecer')).toBeInTheDocument()
    expect(within(first).getByText('bloom')).toBeInTheDocument()
    expect(within(second).getByText('el cerezo')).toBeInTheDocument()
    expect(within(second).getByText('cherry tree')).toBeInTheDocument()
  })

  it("Save on a new word posts its row's sentence, then says Saved", async () => {
    const thread: ThreadRow = {
      id: CHAT_ID,
      title: 'Planning a trip',
      messages: [glossed],
      senses: [
        { id: 11, lexeme_id: 1, lemma: 'florecer', upos: 'VERB', glosses: ['bloom'], saved: true },
      ],
      replying: false,
    }
    vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) => {
      if (path === `/api/conversations/${CHAT_ID}`) return schema.parse(thread)
      if (path === '/api/notes') {
        return schema.parse({
          id: '00000000-0000-4000-8000-00000000e001',
          front: 'el cerezo',
          back: 'cherry tree',
        })
      }
      throw new Error(`Unexpected call to ${path}`)
    })
    setViewport('desktop')
    renderThread()

    const column = await screen.findByRole('complementary', { name: 'Details' })
    const [first, second] = within(column).getAllByRole('listitem')
    if (!first || !second) throw new Error('expected two words')
    // florecer is already saved
    expect(within(first).getByRole('button', { name: 'Saved' })).toBeDisabled()

    fireEvent.click(within(second).getByRole('button', { name: 'Save' }))

    expect(await within(second).findByRole('button', { name: 'Saved' })).toBeDisabled()
    expect(apiFetch).toHaveBeenCalledWith(
      '/api/notes',
      expect.anything(),
      expect.objectContaining({
        method: 'POST',
        json: { sentence_id: SENTENCE_ID, lexeme_id: 2, sense_id: 21 },
      }),
    )
  })

  it('polls while a reply is being glossed, then lists its new words and stops', async () => {
    let glossedYet = false
    vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) => {
      if (path !== `/api/conversations/${CHAT_ID}`) throw new Error(`Unexpected call to ${path}`)
      const message = glossedYet ? glossed : { ...reply, gloss_status: 'pending' as const }
      glossedYet = true
      return schema.parse({
        id: CHAT_ID,
        title: 'Planning a trip',
        messages: [message],
        senses: [],
        replying: false,
      })
    })
    setViewport('desktop')
    renderThread()

    const column = await screen.findByRole('complementary', { name: 'Details' })
    expect(await within(column).findByText('el cerezo', {}, { timeout: 4000 })).toBeInTheDocument()
    const calls = vi.mocked(apiFetch).mock.calls.length
    await new Promise((resolve) => setTimeout(resolve, 1800))
    expect(vi.mocked(apiFetch).mock.calls.length).toBe(calls)
  }, 10000)
})
