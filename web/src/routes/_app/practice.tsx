import { IconTargetArrow } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { EmptyState } from '../../components/EmptyState'

export const Route = createFileRoute('/_app/practice')({
  staticData: { title: 'Practice' },
  component: PracticePage,
})

function PracticePage() {
  return (
    <EmptyState
      icon={IconTargetArrow}
      title="Review your cards"
      body="Exercises that move from recognising a word to producing it."
      arrives="Sprint 2"
    />
  )
}
