import { IconFlame, IconStar } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import { useStreak } from '../../api/queries/streak'
import classes from './HomeHeader.module.css'

export const StreakPill = () => {
  const { streak, xp } = useStreak()

  return (
    <Link to="/profile" className={classes.pill} aria-label={`${streak}-day streak, ${xp} XP`}>
      <span className={classes.stat}>
        <IconFlame size={18} aria-hidden className={classes.flame} />
        {streak}
      </span>
      <span className={classes.stat}>
        <IconStar size={18} aria-hidden className={classes.star} />
        {xp}
      </span>
    </Link>
  )
}
