import { createFileRoute } from '@tanstack/react-router'
import { HomeAside } from '../../components/home/HomeAside'
import { HomeView } from '../../components/home/HomeView'

export const Route = createFileRoute('/_app/')({
  staticData: { title: 'Home', aside: true },
  component: HomePage,
})

function HomePage() {
  return (
    <>
      <HomeView />
      <HomeAside />
    </>
  )
}
