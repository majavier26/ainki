import { MantineProvider } from '@mantine/core'
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Message } from '../../domain/conversation'
import { learner, yoQuieroCorrection } from '../../test/corrections'
import { MessageBubble } from './MessageBubble'
import { useGlossBubble } from './useGlossBubble'

const Bubble = ({ message }: { message: Message }) => (
  <MessageBubble
    message={message}
    lang="es"
    senses={new Map()}
    bubble={useGlossBubble()}
    view="meaning"
    translated={false}
    onToggleTranslation={() => {}}
    onExplain={() => {}}
  />
)

const renderBubble = (message: Message) =>
  render(
    <MantineProvider>
      <Bubble message={message} />
    </MantineProvider>,
  )

describe('CorrectionNote', () => {
  it('shows the better version under my message, with the changed words in bold', () => {
    renderBubble(learner(yoQuieroCorrection()))

    expect(screen.getByText('More natural:')).toBeInTheDocument()
    const better = screen.getByText('visitar')
    expect(better.tagName).toBe('STRONG')
    expect(better.closest('[lang="es"]')).toHaveTextContent('Quiero visitar Kioto y Tokio.')
    // Only the changes are bold: the removed Yo has nothing to bold
    expect(document.querySelectorAll('strong')).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Explain my mistake' })).toBeInTheDocument()
  })

  it('shows nothing under a message without a correction', () => {
    renderBubble(learner(null))

    expect(screen.getByText('Yo quiero que visito Kioto y Tokio.')).toBeInTheDocument()
    expect(screen.queryByText('More natural:')).not.toBeInTheDocument()
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })

  it('never shows under a reply', () => {
    renderBubble({
      id: '00000000-0000-4000-8000-00000000d001',
      role: 'partner',
      body: '¡Qué bien!',
      sentAt: new Date('2027-01-01T09:00:05Z'),
      gloss: { status: 'pending' },
    })

    expect(screen.queryByText('More natural:')).not.toBeInTheDocument()
  })
})
