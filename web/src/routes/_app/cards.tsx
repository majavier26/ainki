import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_app/cards')({
  staticData: { title: 'Cards' },
  component: CardsPage,
})

function CardsPage() {
  return null
}
