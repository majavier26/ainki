import { RightColumn } from '../shell/RightColumn'
import { ActivityCard } from './ActivityCard'
import { StreakCard } from './StreakCard'

/** Home's right column from 1024px: the streak and XP, then Activity. */
export const HomeAside = () => (
  <RightColumn label="Details">
    <StreakCard />
    <ActivityCard />
  </RightColumn>
)
