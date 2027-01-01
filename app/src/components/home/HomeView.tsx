import { IconHome } from '@tabler/icons-react'
import { EmptyState } from '../EmptyState'
import { HomeHeader } from '../shell/HomeHeader'
import classes from './Home.module.css'
import { PracticeCard } from './PracticeCard'

export const HomeView = () => (
  <div className={classes.view}>
    <HomeHeader />
    <PracticeCard />
    <EmptyState
      icon={IconHome}
      title="Pick up where you left off"
      body="Chat, practise or read, from one place."
      arrives="Sprint 5"
    />
  </div>
)
