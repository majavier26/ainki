import { IconFlame, IconStar } from '@tabler/icons-react'
import { useStreak } from '../../api/queries/streak'
import classes from './HomeAside.module.css'

/** Day streak and total XP, in Home's right column on desktop. */
export const StreakCard = () => {
  const { streak, xp } = useStreak()
  return (
    <section className={`${classes.card} ${classes.stats}`} aria-label="Streak and XP">
      <div className={classes.stat}>
        <b className={classes.value}>
          <IconFlame size={20} aria-hidden className={classes.flame} />
          {streak}
        </b>
        <span className={classes.label}>Day streak</span>
      </div>
      <div className={classes.stat}>
        <b className={classes.value}>
          <IconStar size={20} aria-hidden className={classes.star} />
          {xp}
        </b>
        <span className={classes.label}>Total XP</span>
      </div>
    </section>
  )
}
