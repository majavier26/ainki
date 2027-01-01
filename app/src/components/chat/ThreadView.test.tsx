import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch, apiStream, ApiError } from '../../api/http'
import type { MessageRow, ThreadRow } from '../../api/schemas/conversation'
import { manualStream, sseEvent, streamOf } from '../../test/streams'
import { SPANISH_ID } from '../../test/fixtures'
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

describe('ThreadView gloss view and Translate', () => {
  const w = (start: number, end: number, gloss: string) => ({ start, end, gloss, feats: {} })
  const glossed: MessageRow = {
    ...reply,
    body: '¡Qué bonito! ¿Cuándo los vas a ver?',
    gloss_status: 'done',
    sentences: [
      {
        id: 1,
        language_code: 'es',
        text: '¡Qué bonito!',
        translation: 'How lovely!',
        position: 0,
        segments: [
          { id: 's1', gloss: 'how', feats: {}, words: [w(1, 4, 'how')] },
          { id: 's2', gloss: 'lovely', feats: {}, words: [w(5, 11, 'lovely')] },
        ],
      },
      {
        id: 2,
        language_code: 'es',
        text: '¿Cuándo los vas a ver?',
        translation: 'When are you going to see them?',
        position: 1,
        segments: [
          { id: 's1', gloss: 'when', feats: {}, words: [w(1, 7, 'when')] },
          { id: 's2', gloss: 'them', feats: {}, words: [w(8, 11, 'them')] },
          {
            id: 's3',
            gloss: 'are going to',
            feats: {},
            words: [w(12, 15, 'are going'), w(16, 17, 'to')],
          },
          { id: 's4', gloss: 'see', feats: {}, words: [w(18, 21, 'see')] },
        ],
      },
    ],
    new_terms: [],
  }

  /** Resolves or fails the PATCH when the test says so */
  let patch: { resolve: () => void; reject: (error: Error) => void }

  beforeEach(() => {
    saved = threadRow([hola, glossed])
    const read = vi.mocked(apiFetch).getMockImplementation()
    vi.mocked(apiFetch).mockImplementation(async (path, schema, init) => {
      if (path === `/api/user-languages/${SPANISH_ID}`) {
        return new Promise((resolve, reject) => {
          patch = { resolve: () => resolve(undefined), reject }
        })
      }
      if (!read) throw new Error('no read mock')
      return read(path, schema, init)
    })
  })

  const switchTo = async (label: string) =>
    fireEvent.click(await screen.findByRole('radio', { name: label }))

  it('Word by word shows each gloss under its word and saves the choice', async () => {
    renderThread()
    expect(await screen.findByRole('button', { name: 'los' })).toBeInTheDocument()

    await switchTo('Word by word')

    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'los' })).toHaveTextContent('losthem'),
    )
    expect(apiFetch).toHaveBeenCalledWith(
      `/api/user-languages/${SPANISH_ID}`,
      expect.anything(),
      expect.objectContaining({ method: 'PATCH', json: { gloss_view: 'word_by_word' } }),
    )
    await act(async () => patch.resolve())
    expect(screen.getByRole('radio', { name: 'Word by word' })).toBeChecked()
  })

  it('switches back when saving fails', async () => {
    renderThread()
    await switchTo('Word by word')
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'los' })).toHaveTextContent('losthem'),
    )

    await act(async () => patch.reject(new ApiError(500, 'Server error')))

    await waitFor(() => expect(screen.getByRole('radio', { name: 'Meaning' })).toBeChecked())
    expect(screen.getByRole('button', { name: 'los' })).toHaveTextContent(/^los$/)
  })

  it('Translate shows the reply in English, and Hide translation hides it', async () => {
    renderThread()

    fireEvent.click(await screen.findByRole('button', { name: 'Translate' }))
    expect(screen.getByText('How lovely! When are you going to see them?')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Hide translation' }))
    expect(
      screen.queryByText('How lovely! When are you going to see them?'),
    ).not.toBeInTheDocument()
  })

  it('leaves Translate out when no sentence has a translation', async () => {
    const untranslated = {
      ...glossed,
      sentences: glossed.sentences?.map((sentence) => ({ ...sentence, translation: undefined })),
    }
    saved = threadRow([hola, untranslated])
    renderThread()

    expect(await screen.findByRole('button', { name: 'los' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Translate' })).not.toBeInTheDocument()
  })
})

describe('ThreadView Add to cards', () => {
  const NOTE_ID = '00000000-0000-4000-8000-00000000e001'
  const andén = (start: number) => ({
    start,
    end: start + 5,
    gloss: 'platform',
    lexeme: 7,
    sense: 70,
    feats: {},
  })
  // El andén. Otro andén. The same word and meaning in two sentences
  const glossed: MessageRow = {
    ...reply,
    body: 'El andén. Otro andén.',
    gloss_status: 'done',
    sentences: [
      {
        id: 1,
        language_code: 'es',
        text: 'El andén.',
        position: 0,
        segments: [
          {
            id: 's1',
            gloss: 'the platform',
            feats: {},
            words: [{ start: 0, end: 2, gloss: 'the', feats: {} }, andén(3)],
          },
        ],
      },
      {
        id: 2,
        language_code: 'es',
        text: 'Otro andén.',
        position: 1,
        segments: [
          {
            id: 's1',
            gloss: 'another',
            feats: {},
            words: [{ start: 0, end: 4, gloss: 'another', feats: {} }],
          },
          { id: 's2', gloss: 'platform', feats: {}, words: [andén(5)] },
        ],
      },
    ],
    new_terms: [],
  }
  const sense = (saved: boolean) => ({
    id: 70,
    lexeme_id: 7,
    lemma: 'andén',
    upos: 'NOUN',
    noun_class_hint: 'el',
    glosses: ['platform'],
    saved,
  })

  /** Answers or fails the save when the test says so */
  let save: { resolve: () => void; reject: (error: Error) => void }

  const serve = (saved: boolean) => {
    const thread = { ...threadRow([hola, glossed]), senses: [sense(saved)] }
    vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) => {
      if (path === `/api/conversations/${CHAT_ID}`) return schema.parse(thread)
      if (path === '/api/word-lookups') return undefined
      if (path === '/api/notes') {
        return new Promise((resolve, reject) => {
          save = {
            resolve: () =>
              resolve(schema.parse({ id: NOTE_ID, front: 'el andén', back: 'platform' })),
            reject,
          }
        })
      }
      throw new Error(`Unexpected call to ${path}`)
    })
  }

  const openBubble = async (index: number) => {
    const words = await screen.findAllByRole('button', { name: 'andén' })
    const word = words[index]
    if (!word) throw new Error(`no andén number ${index}`)
    fireEvent.click(word)
    return screen.findByRole('dialog')
  }

  const calls = (to: string) => vi.mocked(apiFetch).mock.calls.filter(([path]) => path === to)
  const notePosts = () => calls('/api/notes')
  const threadReads = () => calls(`/api/conversations/${CHAT_ID}`).length

  it('posts the sentence, word and meaning, then every bubble for that meaning says Saved', async () => {
    serve(false)
    renderThread()
    const bubble = await openBubble(0)

    fireEvent.click(within(bubble).getByRole('button', { name: 'Add to cards' }))

    const saving = await within(bubble).findByRole('button', { name: 'Saving…' })
    expect(saving).toBeDisabled()
    expect(notePosts()).toEqual([
      [
        '/api/notes',
        expect.anything(),
        { method: 'POST', json: { sentence_id: 1, lexeme_id: 7, sense_id: 70 } },
      ],
    ])
    await act(async () => save.resolve())
    const done = await within(bubble).findByRole('button', { name: 'Saved' })
    expect(done).toBeDisabled()
    expect(done).toHaveAttribute('aria-pressed', 'true')

    // The other sentence's andén, with no refetch
    const reads = threadReads()
    const other = await openBubble(1)
    expect(within(other).getByRole('button', { name: 'Saved' })).toBeDisabled()
    expect(threadReads()).toBe(reads)
  })

  it('a meaning already saved shows Saved, which cannot be pressed', async () => {
    serve(true)
    renderThread()
    const bubble = await openBubble(0)

    const done = within(bubble).getByRole('button', { name: 'Saved' })
    expect(done).toBeDisabled()
    expect(done).toHaveAttribute('aria-pressed', 'true')
    fireEvent.click(done)
    expect(notePosts()).toEqual([])
  })

  it('a failed save shows the error line and the button again', async () => {
    serve(false)
    renderThread()
    const bubble = await openBubble(0)
    fireEvent.click(within(bubble).getByRole('button', { name: 'Add to cards' }))
    await waitFor(() => expect(notePosts()).toHaveLength(1))

    await act(async () => save.reject(new ApiError(500, 'Server error')))

    expect(await within(bubble).findByRole('alert')).toHaveTextContent("Couldn't save. Try again.")
    const again = within(bubble).getByRole('button', { name: 'Add to cards' })
    expect(again).toBeEnabled()
    expect(again).toHaveAttribute('aria-pressed', 'false')
  })

  it('a word with no meaning has no Add to cards', async () => {
    serve(false)
    renderThread()
    fireEvent.click(await screen.findByRole('button', { name: 'El' }))

    const bubble = await screen.findByRole('dialog')
    expect(within(bubble).queryByRole('button', { name: 'Add to cards' })).not.toBeInTheDocument()
  })
})
