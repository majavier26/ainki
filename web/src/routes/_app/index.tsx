import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_app/')({
  staticData: { title: 'Home' },
  component: HomePage,
})

function HomePage() {
  return null
}
