import { createFileRoute } from '@tanstack/react-router'
import { HomeView } from '../../components/home/HomeView'

export const Route = createFileRoute('/_app/')({
  staticData: { title: 'Home' },
  component: HomePage,
})

function HomePage() {
  return <HomeView />
}
