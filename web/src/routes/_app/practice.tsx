import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_app/practice')({
  staticData: { title: 'Practice' },
  component: PracticePage,
})

function PracticePage() {
  return null
}
