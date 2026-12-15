import { IconCards } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { EmptyState } from '../../components/EmptyState'

export const Route = createFileRoute('/_app/cards')({
  staticData: { title: 'Cards' },
  component: CardsPage,
})

function CardsPage() {
  return (
    <EmptyState
      icon={IconCards}
      title="Your words"
      body="Every word you save, with where it came from."
      arrives="Sprint 1"
    />
  )
}
