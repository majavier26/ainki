import classes from './TabBar.module.css'

type Props = { count: number }

export const TabBadge = ({ count }: Props) => {
  if (count <= 0) return null
  return <span className={classes.badge}>{count > 99 ? '99+' : count}</span>
}
