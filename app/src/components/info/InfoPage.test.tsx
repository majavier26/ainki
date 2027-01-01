import { MantineProvider } from '@mantine/core'
import { IconCards } from '@tabler/icons-react'
import { act, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setViewport } from '../../test/viewport'
import { theme } from '../../theme'
import { InfoPage } from './InfoPage'

/** The observers the page made, so a test can report Start scrolling */
let observers: { callback: IntersectionObserverCallback; options?: IntersectionObserverInit }[] = []

class FakeIntersectionObserver {
  constructor(callback: IntersectionObserverCallback, options?: IntersectionObserverInit) {
    observers.push({ callback, options })
  }
  observe() {}
  unobserve() {}
  disconnect() {}
  takeRecords() {
    return []
  }
}

/** Reports Start as above the top (scrolled away) or in view */
const report = (away: boolean) => {
  const latest = observers.at(-1)
  if (!latest) throw new Error('No observer')
  const entry = {
    isIntersecting: !away,
    boundingClientRect: { top: away ? -40 : 300 },
    rootBounds: { top: 61 },
  } as unknown as IntersectionObserverEntry
  act(() => latest.callback([entry], {} as IntersectionObserver))
}

const renderPage = (withStart = true) =>
  render(
    <MantineProvider theme={theme} env="test">
      <InfoPage
        title="Review your cards"
        line="Spanish · 4 due now"
        tone="practice"
        icon={IconCards}
        start={withStart ? { kind: 'button', label: 'Start', xp: 8, onClick: () => {} } : undefined}
      >
        <p>The list</p>
      </InfoPage>
    </MantineProvider>,
  )

beforeEach(() => {
  observers = []
  vi.stubGlobal('IntersectionObserver', FakeIntersectionObserver)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('InfoPage', () => {
  it('keeps the bar and the round button away, and out of reach, while Start is in view', () => {
    renderPage()
    report(false)

    // Inert: hidden from screen readers and skipped by Tab
    expect(screen.queryByRole('button', { name: 'Review your cards' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Start, plus 8 XP' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start · +8 XP' })).toBeInTheDocument()
    const bar = screen.getByRole('banner', { hidden: true })
    expect(bar).toHaveAttribute('inert')
    expect(bar).toHaveAttribute('aria-hidden', 'true')
  })

  it('slides the bar in and shows the round button once Start scrolls under the top', () => {
    renderPage()
    report(true)

    expect(screen.getByRole('button', { name: 'Review your cards' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start, plus 8 XP' })).toBeInTheDocument()
    expect(screen.getByRole('banner')).not.toHaveAttribute('inert')

    report(false)
    expect(screen.queryByRole('button', { name: 'Review your cards' })).not.toBeInTheDocument()
  })

  it("watches Start with the bar's height as the top margin", () => {
    renderPage()

    expect(observers.at(-1)?.options?.rootMargin).toMatch(/^-\d+px 0px 0px 0px$/)
  })

  it('never collapses without a Start, and has no round button', () => {
    renderPage(false)

    expect(observers).toHaveLength(0)
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })
})

describe('InfoPage from 1024px', () => {
  it('puts a small Start in the bar, and has no round button', () => {
    setViewport('desktop')
    renderPage()
    report(true)

    const bar = screen.getByRole('banner')
    expect(within(bar).getByRole('button', { name: 'Start · +8 XP' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Start, plus 8 XP' })).not.toBeInTheDocument()
  })

  it('has no Start in the bar below 1024px: the round button has it', () => {
    renderPage()
    report(true)

    const bar = screen.getByRole('banner')
    expect(within(bar).queryByRole('button', { name: /Start/ })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Start, plus 8 XP' })).toBeInTheDocument()
  })
})
