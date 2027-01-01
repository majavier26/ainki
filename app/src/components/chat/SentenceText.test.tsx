import { MantineProvider } from '@mantine/core'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Message, Sense } from '../../domain/conversation'
import type { Group, Sentence, Word } from '../../domain/sentence'
import { MessageBubble } from './MessageBubble'
import { SentenceText } from './SentenceText'
import type { Lookup } from '../../domain/bubble'
import { HOVER_CLOSE_MS, LOOKUP_HOVER_MS, useGlossBubble } from './useGlossBubble'

const word = (start: number, end: number, gloss = '', senseId: number | null = null): Word => ({
  start,
  end,
  gloss,
  lexemeId: null,
  senseId,
  reading: null,
  feats: {},
  morphs: [],
})

const plain = (id: string, gloss: string, ...words: Word[]): Group => ({
  kind: 'plain',
  id,
  gloss,
  feats: {},
  words,
})

const sense = (
  id: number,
  lemma: string,
  glosses: string[],
  extra: Partial<Sense> = {},
): Sense => ({
  id,
  lexemeId: id * 10,
  lemma,
  upos: 'VERB',
  nounClassHint: null,
  reading: null,
  literal: null,
  glosses,
  saved: false,
  ...extra,
})

// Le echo mucho de menos.
const idiom: Sentence = {
  id: 1,
  text: 'Le echo mucho de menos.',
  translation: 'I miss him a lot.',
  groups: [
    plain('s1', 'him', word(0, 2, 'him')),
    {
      kind: 'idiom',
      id: 's2',
      lexemeId: 900,
      senseId: 90,
      gloss: 'miss',
      feats: {},
      words: [word(3, 7, 'throw'), word(14, 16, 'of'), word(17, 22, 'less')],
    },
    plain('s3', 'a lot', word(8, 13, 'a lot')),
  ],
}

// No intentes sacarlo tú.
const intentes: Sentence = {
  id: 2,
  text: 'No intentes sacarlo tú.',
  translation: "Don't try to take it out yourself.",
  groups: [
    plain('s1', "don't try", word(0, 2, 'not', 1), word(3, 11, 'you try', 2)),
    plain('s2', 'to take it out yourself', word(12, 19, 'take it out', 3), word(20, 22, 'you', 4)),
  ],
}

// Eso es muy serio. es, muy and serio are three groups (S1-02)
const serio: Sentence = {
  id: 3,
  text: 'Eso es muy serio.',
  translation: "That's very serious.",
  groups: [
    plain('s1', 'that', word(0, 3, 'that')),
    plain('s2', 'is', word(4, 6, 'is')),
    plain('s3', 'very', word(7, 10, 'very')),
    plain('s4', 'serious', word(11, 16, 'serious', 5)),
  ],
}

const senses = new Map<number, Sense>([
  [2, sense(2, 'intentar', ['try'])],
  [5, sense(5, 'serio', ['serious', 'grave', 'Serious'], { upos: 'ADJ' })],
  [90, sense(90, 'echar de menos', ['miss', 'long for'], { upos: 'VERB' })],
])

type ThreadProps = { sentences: Sentence[]; onLookup?: (lookup: Lookup) => void }

const Thread = ({ sentences, onLookup }: ThreadProps) => {
  const bubble = useGlossBubble(onLookup)
  return (
    <>
      {sentences.map((s) => (
        <p key={s.id}>
          <SentenceText sentence={s} senses={senses} bubble={bubble} view="meaning" />
        </p>
      ))}
      <button type="button">outside</button>
    </>
  )
}

const renderIn = (ui: React.ReactNode) => render(<MantineProvider>{ui}</MantineProvider>)
const renderThread = (...sentences: Sentence[]) => renderIn(<Thread sentences={sentences} />)
const wordButton = (name: string) => screen.getByRole('button', { name })
const mouse = { pointerType: 'mouse' }

afterEach(() => {
  vi.useRealTimers()
})

describe('SentenceText', () => {
  it('renders every word as a button and keeps the text around them', () => {
    renderThread(idiom)

    expect(screen.getAllByRole('button', { name: /^(?!outside)/ }).map((b) => b.textContent)).toEqual([
      'Le', 'echo', 'mucho', 'de', 'menos',
    ]) // prettier-ignore
    expect(document.body.textContent).toContain('Le echo mucho de menos.')
  })

  it('focusing a word highlights every word of its group, even a split one', () => {
    renderThread(idiom)

    fireEvent.focus(wordButton('echo'))

    expect(wordButton('menos')).toHaveAttribute('data-active')
    expect(wordButton('de')).toHaveAttribute('data-active')
    expect(wordButton('mucho')).not.toHaveAttribute('data-active')
  })

  it('the words of one group share a tone, and neighbouring groups differ', () => {
    renderThread(idiom)
    const tone = (name: string) => wordButton(name).className

    expect(tone('echo')).toBe(tone('menos'))
    expect(tone('echo')).not.toBe(tone('mucho'))
    expect(tone('Le')).not.toBe(tone('echo'))
  })
})

describe('The gloss bubble', () => {
  it("shows the group's meaning, then the base form, then the meaning's glosses", async () => {
    renderThread(intentes)

    fireEvent.click(wordButton('intentes'))

    const dialog = await screen.findByRole('dialog')
    expect([...dialog.querySelectorAll('p')].map((p) => p.textContent)).toEqual([
      "don't try",
      'intentar',
      'try',
    ])
  })

  it('shows only the tapped group, and leaves out glosses that repeat the meaning', async () => {
    renderThread(serio)

    fireEvent.click(wordButton('serio'))

    const dialog = await screen.findByRole('dialog')
    expect([...dialog.querySelectorAll('p')].map((p) => p.textContent)).toEqual([
      'serious',
      'serio',
      'grave',
    ])
    expect(dialog).not.toHaveTextContent('very')
  })

  it("an idiom shows its meaning, its literal reading, and the idiom's base form", async () => {
    renderThread(idiom)

    fireEvent.click(wordButton('menos'))

    const dialog = await screen.findByRole('dialog')
    expect([...dialog.querySelectorAll('p')].map((p) => p.textContent)).toEqual([
      'miss',
      'throw of less',
      'echar de menos',
      'long for',
    ])
  })

  it('a word whose meaning is unknown shows only its group meaning', async () => {
    renderThread(serio)

    fireEvent.click(wordButton('Eso'))

    const dialog = await screen.findByRole('dialog')
    expect([...dialog.querySelectorAll('p')].map((p) => p.textContent)).toEqual(['that'])
  })

  it('Escape closes it, and tapping the word again closes it', async () => {
    renderThread(serio)

    fireEvent.click(wordButton('serio'))
    await screen.findByRole('dialog')
    fireEvent.keyDown(wordButton('serio'), { key: 'Escape' })
    await vi.waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())

    fireEvent.click(wordButton('serio'))
    await screen.findByRole('dialog')
    fireEvent.click(wordButton('serio'))
    await vi.waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('one bubble is open at a time: tapping another word moves it', async () => {
    renderThread(serio, intentes)

    fireEvent.click(wordButton('serio'))
    await screen.findByRole('dialog')
    fireEvent.click(wordButton('intentes'))

    await vi.waitFor(() => expect(screen.getByRole('dialog')).toHaveTextContent("don't try"))
    expect(screen.getAllByRole('dialog')).toHaveLength(1)
  })

  it('a mouse on a word opens its bubble at once, and leaving closes it', async () => {
    renderThread(serio)

    fireEvent.pointerEnter(wordButton('serio'), mouse)
    expect(await screen.findByRole('dialog')).toHaveTextContent('serious')

    fireEvent.pointerLeave(wordButton('serio'), mouse)
    await vi.waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('moving from the word into the bubble keeps it open', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    renderThread(serio)

    fireEvent.pointerEnter(wordButton('serio'), mouse)
    const dialog = await screen.findByRole('dialog')
    fireEvent.pointerLeave(wordButton('serio'), mouse)
    fireEvent.pointerEnter(dialog, mouse)
    act(() => vi.advanceTimersByTime(HOVER_CLOSE_MS * 2))

    expect(screen.getByRole('dialog')).toBeInTheDocument()
  })

  it('a clicked bubble stays pinned while the mouse moves over other words', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    renderThread(serio)

    fireEvent.click(wordButton('serio'))
    await screen.findByRole('dialog')
    fireEvent.pointerLeave(wordButton('serio'), mouse)
    fireEvent.pointerEnter(wordButton('muy'), mouse)
    act(() => vi.advanceTimersByTime(HOVER_CLOSE_MS * 2))

    expect(screen.getByRole('dialog')).toHaveTextContent('serious')
  })

  it('touch never opens a bubble by hovering', () => {
    renderThread(serio)

    fireEvent.pointerEnter(wordButton('serio'), { pointerType: 'touch' })

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})

describe('Word lookups', () => {
  // Eso es muy serio, with a lexeme on serio
  const serioWithLexeme: Sentence = {
    ...serio,
    groups: serio.groups.map((group): Group =>
      group.id === 's4'
        ? { ...group, words: group.words.map((w): Word => ({ ...w, lexemeId: 55 })) }
        : group,
    ),
  }
  const renderLogging = (sentence: Sentence) => {
    const onLookup = vi.fn<(lookup: Lookup) => void>()
    renderIn(<Thread sentences={[sentence]} onLookup={onLookup} />)
    return onLookup
  }

  it('tapping a word logs it once; closing it and reopening it straight away logs nothing more', async () => {
    const onLookup = renderLogging(serioWithLexeme)

    fireEvent.click(wordButton('serio'))
    await screen.findByRole('dialog')
    expect(onLookup).toHaveBeenCalledExactlyOnceWith({ sentenceId: 3, segment: 's4', lexemeId: 55 })

    fireEvent.click(wordButton('serio'))
    await vi.waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    fireEvent.click(wordButton('serio'))
    await screen.findByRole('dialog')

    expect(onLookup).toHaveBeenCalledOnce()
  })

  it('an idiom is logged with its own lexeme', async () => {
    const onLookup = renderLogging(idiom)

    fireEvent.click(wordButton('menos'))
    await screen.findByRole('dialog')

    expect(onLookup).toHaveBeenCalledExactlyOnceWith({
      sentenceId: 1,
      segment: 's2',
      lexemeId: 900,
    })
  })

  it('a word without a lexeme logs nothing', async () => {
    const onLookup = renderLogging(idiom)

    fireEvent.click(wordButton('Le'))
    await screen.findByRole('dialog')

    expect(onLookup).not.toHaveBeenCalled()
  })

  it('a hovered bubble is logged only once it has stayed open for half a second', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const onLookup = renderLogging(serioWithLexeme)

    fireEvent.pointerEnter(wordButton('serio'), mouse)
    await screen.findByRole('dialog')
    act(() => vi.advanceTimersByTime(LOOKUP_HOVER_MS - 100))
    expect(onLookup).not.toHaveBeenCalled()

    act(() => vi.advanceTimersByTime(200))
    expect(onLookup).toHaveBeenCalledOnce()
  })

  it('skimming past a word with the mouse logs nothing', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const onLookup = renderLogging(serioWithLexeme)

    fireEvent.pointerEnter(wordButton('serio'), mouse)
    await screen.findByRole('dialog')
    fireEvent.pointerLeave(wordButton('serio'), mouse)
    // The bubble closes first, and React re-renders before the lookup's half second is up
    act(() => vi.advanceTimersByTime(HOVER_CLOSE_MS * 2))
    act(() => vi.advanceTimersByTime(LOOKUP_HOVER_MS * 2))

    await vi.waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(onLookup).not.toHaveBeenCalled()
  })
})

describe('MessageBubble', () => {
  const reply = (gloss: Message['gloss']): Message => ({
    id: '00000000-0000-4000-8000-00000000d001',
    role: 'partner',
    body: 'Le echo mucho de menos.',
    sentAt: new Date('2027-01-01T09:00:00Z'),
    gloss,
  })

  const Bubble = ({ message }: { message: Message }) => (
    <MessageBubble
      message={message}
      lang="es"
      senses={senses}
      bubble={useGlossBubble()}
      view="meaning"
      translated={false}
      onToggleTranslation={() => {}}
      onExplain={() => {}}
    />
  )

  it.each([['pending' as const], ['failed' as const]])('a %s reply is plain text', (status) => {
    renderIn(<Bubble message={reply({ status })} />)

    expect(screen.getByText('Le echo mucho de menos.')).toBeInTheDocument()
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('a glossed reply is underlined word by word', () => {
    renderIn(<Bubble message={reply({ status: 'done', sentences: [idiom], newTerms: [] })} />)

    const words = screen.getAllByRole('button').filter((button) => button.dataset.group)
    expect(words).toHaveLength(5)
  })
})
