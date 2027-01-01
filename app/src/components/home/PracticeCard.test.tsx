import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { keys } from '../../api/keys'
import type { ReviewSummary } from '../../domain/review'
import { SPANISH_ID } from '../../test/fixtures'
import { renderShellAt, testQueryClient } from '../../test/renderShell'
import { PracticeCard } from './PracticeCard'

const renderWith = (summary: ReviewSummary) => {
  const queryClient = testQueryClient()
  queryClient.setQueryData(keys.reviewSummary(SPANISH_ID), summary)
  renderShellAt('/', queryClient, { '/': PracticeCard })
}

describe('PracticeCard', () => {
  it('shows the cards due, what they are, and Start', async () => {
    renderWith({ due: 14, new: 10, total: 24, nextDueAt: null })

    const card = await screen.findByRole('region', { name: '24 cards due' })
    expect(within(card).getByText('14 to review · 10 new')).toBeInTheDocument()
    expect(within(card).getByRole('link', { name: 'Start' })).toHaveAttribute('href', '/practice')
  })

  it('says 1 card, and leaves out a part that is 0', async () => {
    renderWith({ due: 0, new: 1, total: 1, nextDueAt: null })

    const card = await screen.findByRole('region', { name: '1 card due' })
    expect(within(card).getByText('1 new')).toBeInTheDocument()
  })

  it('with nothing due: when the next card comes, and no Start', async () => {
    renderWith({ due: 0, new: 0, total: 0, nextDueAt: new Date(Date.now() + 3 * 3_600_000) })

    const card = await screen.findByRole('region', { name: 'Nothing due right now' })
    expect(within(card).getByText('Next card in 3h')).toBeInTheDocument()
    expect(within(card).queryByRole('link', { name: 'Start' })).not.toBeInTheDocument()
  })

  it('with nothing scheduled', async () => {
    renderWith({ due: 0, new: 0, total: 0, nextDueAt: null })

    const card = await screen.findByRole('region', { name: 'Nothing due right now' })
    expect(within(card).getByText('Nothing scheduled yet')).toBeInTheDocument()
  })
})
