import { Button } from '@mantine/core'
import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'
import { setViewport } from '../../test/viewport'
import { KeyHint, PracticeLayout, ResultBand } from './PracticeLayout'

const Session = () => (
  <PracticeLayout
    progress={{ done: 5, total: 14 }}
    footer={
      <>
        <Button variant="default">Skip</Button>
        <KeyHint>Press 1 to 4 to choose</KeyHint>
        <Button>Check</Button>
      </>
    }
  >
    <h1>What does this mean?</h1>
  </PracticeLayout>
)

const Checked = () => (
  <PracticeLayout
    progress={{ done: 5, total: 14 }}
    footer={<Button>Check</Button>}
    result={
      <ResultBand tone="wrong" title="Not quite" actions={<Button>Continue</Button>}>
        <span>Answer: the timetable</span>
      </ResultBand>
    }
  >
    <h1>What does this mean?</h1>
  </PracticeLayout>
)

describe('PracticeLayout', () => {
  it('shows End practice, the progress and the bottom bar', async () => {
    renderShellAt('/practice', undefined, { '/practice': Session })

    expect(await screen.findByRole('link', { name: 'End practice' })).toHaveAttribute('href', '/')
    const progress = screen.getByRole('progressbar', { name: 'Practice progress' })
    expect(progress).toHaveAttribute('aria-valuenow', '5')
    expect(progress).toHaveAttribute('aria-valuemax', '14')
    expect(screen.getByText('5 / 14')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Check' })).toBeInTheDocument()
    expect(screen.getByText('Press 1 to 4 to choose')).toBeInTheDocument()
  })

  it('after Check, the result band takes the bottom bar’s place', async () => {
    renderShellAt('/practice', undefined, { '/practice': Checked })

    expect(await screen.findByRole('heading', { name: 'Not quite' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Continue' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Check' })).not.toBeInTheDocument()
  })

  it.each(['phone', 'desktop'] as const)(
    'on the %s: no tab bar, no sidebar, around practice',
    async (size) => {
      setViewport(size)
      renderShellAt('/practice', undefined, { '/practice': Session })

      await screen.findByRole('link', { name: 'End practice' })
      expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument()
      expect(screen.queryByRole('link', { name: 'Profile' })).not.toBeInTheDocument()
    },
  )
})
