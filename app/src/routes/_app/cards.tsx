import { createFileRoute } from '@tanstack/react-router'
import { CardsEmpty } from '../../components/cards/CardsEmpty'

export const Route = createFileRoute('/_app/cards')({
  staticData: { title: 'Cards' },
  component: CardsPage,
})

function CardsPage() {
  return <CardsEmpty />
}
