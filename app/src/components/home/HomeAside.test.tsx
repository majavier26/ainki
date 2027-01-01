import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderShellAt } from '../../test/renderShell'
import { setViewport } from '../../test/viewport'
import { HomeAside } from './HomeAside'

describe('HomeAside', () => {
  it('from 1024px: a right column with the streak and XP, and Activity', async () => {
    setViewport('desktop')
    renderShellAt('/', undefined, { '/': HomeAside })

    const column = await screen.findByRole('complementary', { name: 'Details' })
    const stats = within(column).getByRole('region', { name: 'Streak and XP' })
    expect(within(stats).getByText('Day streak')).toBeInTheDocument()
    expect(within(stats).getByText('Total XP')).toBeInTheDocument()
    expect(within(column).getByRole('heading', { name: 'Activity' })).toBeInTheDocument()
    expect(
      within(column).getByRole('img', { name: 'Practice on 0 of the last 84 days' }),
    ).toBeInTheDocument()
  })

  it('below 1024px: no right column', async () => {
    renderShellAt('/', undefined, { '/': HomeAside })

    await screen.findByRole('navigation', { name: 'Main' })
    expect(screen.queryByRole('complementary')).not.toBeInTheDocument()
  })
})
