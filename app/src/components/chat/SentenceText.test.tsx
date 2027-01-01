import { MantineProvider } from '@mantine/core'
import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { Message } from '../../domain/conversation'
import type { Group, Sentence, Word } from '../../domain/sentence'
import { MessageBubble } from './MessageBubble'
import { SentenceText } from './SentenceText'

const word = (start: number, end: number): Word => ({
  start,
  end,
  gloss: '',
  lexemeId: null,
  senseId: null,
  reading: null,
  feats: {},
  morphs: [],
})

const group = (id: string, ...words: Word[]): Group => ({
  kind: 'plain',
  id,
  gloss: '',
  feats: {},
  words,
})

// Le echo mucho de menos.
const idiom: Sentence = {
  id: 1,
  text: 'Le echo mucho de menos.',
  translation: 'I miss him a lot.',
  groups: [
    group('s1', word(0, 2)),
    group('s2', word(3, 7), word(14, 16), word(17, 22)),
    group('s3', word(8, 13)),
  ],
}

const renderIn = (ui: React.ReactNode) => render(<MantineProvider>{ui}</MantineProvider>)

describe('SentenceText', () => {
  it('renders every word as a button and keeps the text around them', () => {
    renderIn(<SentenceText sentence={idiom} />)

    expect(screen.getAllByRole('button').map((b) => b.textContent)).toEqual([
      'Le', 'echo', 'mucho', 'de', 'menos',
    ]) // prettier-ignore
    expect(document.body.textContent).toContain('Le echo mucho de menos.')
  })

  it('focusing a word highlights every word of its group, even a split one', () => {
    renderIn(<SentenceText sentence={idiom} />)

    fireEvent.focus(screen.getByRole('button', { name: 'echo' }))

    expect(screen.getByRole('button', { name: 'menos' })).toHaveAttribute('data-active')
    expect(screen.getByRole('button', { name: 'de' })).toHaveAttribute('data-active')
    expect(screen.getByRole('button', { name: 'mucho' })).not.toHaveAttribute('data-active')
  })

  it('the words of one group share a tone, and neighbouring groups differ', () => {
    renderIn(<SentenceText sentence={idiom} />)
    const tone = (name: string) => screen.getByRole('button', { name }).className

    expect(tone('echo')).toBe(tone('menos'))
    expect(tone('echo')).not.toBe(tone('mucho'))
    expect(tone('Le')).not.toBe(tone('echo'))
  })

  it('tapping a word reports its group and word', () => {
    const onWordTap = vi.fn()
    renderIn(<SentenceText sentence={idiom} onWordTap={onWordTap} />)

    fireEvent.click(screen.getByRole('button', { name: 'menos' }))

    expect(onWordTap).toHaveBeenCalledWith(
      expect.objectContaining({ groupId: 's2', word: idiom.groups[1]?.words[2] }),
    )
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

  it.each([['pending' as const], ['failed' as const]])('a %s reply is plain text', (status) => {
    renderIn(<MessageBubble message={reply({ status })} lang="es" />)

    expect(screen.getByText('Le echo mucho de menos.')).toBeInTheDocument()
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('a glossed reply is underlined word by word', () => {
    renderIn(
      <MessageBubble
        message={reply({ status: 'done', sentences: [idiom], newTerms: [] })}
        lang="es"
      />,
    )

    expect(screen.getAllByRole('button')).toHaveLength(5)
  })
})
