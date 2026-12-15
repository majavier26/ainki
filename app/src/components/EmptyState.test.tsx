import { IconCards } from '@tabler/icons-react'
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { EmptyState } from './EmptyState'

describe('EmptyState', () => {
  it('shows its title, body and when the feature arrives', () => {
    render(<EmptyState icon={IconCards} title="Your words" body="Every word." arrives="Sprint 1" />)

    expect(screen.getByRole('heading', { name: 'Your words' })).toBeInTheDocument()
    expect(screen.getByText('Every word.')).toBeInTheDocument()
    expect(screen.getByText('Arrives in Sprint 1')).toBeInTheDocument()
  })
})
