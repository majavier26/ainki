import type { Icon } from '@tabler/icons-react'
import type { ReactNode } from 'react'
import classes from './EmptyState.module.css'

type Props = {
  icon: Icon
  title: string
  body: string
  /** When the feature lands, such as 'Sprint 1'. Left out once it has. */
  arrives?: string
  /** What to do about it, such as a New chat button */
  action?: ReactNode
}

export const EmptyState = ({ icon: StateIcon, title, body, arrives, action }: Props) => (
  <section className={classes.root}>
    <div className={classes.icon} aria-hidden>
      <StateIcon size={36} stroke={1.75} />
    </div>
    <h2 className={classes.title}>{title}</h2>
    <p className={classes.body}>{body}</p>
    {arrives && <p className={classes.arrives}>Arrives in {arrives}</p>}
    {action && <div className={classes.action}>{action}</div>}
  </section>
)
