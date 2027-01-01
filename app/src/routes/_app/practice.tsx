import { IconTargetArrow } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { EmptyState } from '../../components/EmptyState'
import { PracticeLayout } from '../../components/practice/PracticeLayout'

export const Route = createFileRoute('/_app/practice')({
  staticData: { title: 'Practice', fullScreen: 'always' },
  component: PracticePage,
})

function PracticePage() {
  return (
    <PracticeLayout>
      <EmptyState
        icon={IconTargetArrow}
        title="Review your cards"
        body="Exercises that move from recognising a word to producing it."
        arrives="Sprint 2"
      />
    </PracticeLayout>
  )
}
