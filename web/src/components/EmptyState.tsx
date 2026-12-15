import type { Icon } from '@tabler/icons-react'
import classes from './EmptyState.module.css'

type Props = {
  icon: Icon
  title: string
  body: string
  /** When the feature lands, such as 'Sprint 1' */
  arrives: string
}

export const EmptyState = ({ icon: StateIcon, title, body, arrives }: Props) => (
  <section className={classes.root}>
    <div className={classes.icon} aria-hidden>
      <StateIcon size={36} stroke={1.75} />
    </div>
    <h2 className={classes.title}>{title}</h2>
    <p className={classes.body}>{body}</p>
    <p className={classes.arrives}>Arrives in {arrives}</p>
  </section>
)
