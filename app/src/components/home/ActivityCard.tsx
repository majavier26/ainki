import { useActivity } from '../../api/queries/activity'
import { activityCells } from '../../domain/activity'
import classes from './HomeAside.module.css'

const LEVEL_CLASS = [classes.level0, classes.level1, classes.level2, classes.level3, classes.level4]

/** Practice over the last 12 weeks, a square a day, in Home's right column on desktop. */
export const ActivityCard = () => {
  const days = useActivity()
  const cells = activityCells(days, new Date())
  const practised = cells.filter((cell) => cell.count > 0).length

  return (
    <section className={`${classes.card} ${classes.activity}`} aria-labelledby="activity-title">
      <div className={classes.activityHead}>
        <h2 id="activity-title" className={classes.activityTitle}>
          Activity
        </h2>
        <span className={classes.label}>Last 12 weeks</span>
      </div>
      <div
        className={classes.grid}
        role="img"
        aria-label={`Practice on ${practised} of the last 84 days`}
      >
        {cells.map((cell) => (
          <i
            key={cell.date}
            className={`${classes.square} ${cell.level === null ? classes.future : LEVEL_CLASS[cell.level]}`}
            title={`${cell.date}: ${cell.count}`}
          />
        ))}
      </div>
    </section>
  )
}
