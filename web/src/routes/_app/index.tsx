import { IconHome } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { EmptyState } from '../../components/EmptyState'

export const Route = createFileRoute('/_app/')({
  staticData: { title: 'Home' },
  component: HomePage,
})

function HomePage() {
  return (
    <EmptyState
      icon={IconHome}
      title="Pick up where you left off"
      body="Chat, practise or read, from one place."
      arrives="Sprint 5"
    />
  )
}
