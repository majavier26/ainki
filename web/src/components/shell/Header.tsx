import classes from './Header.module.css'
import { StreakPill } from './StreakPill'

type Props = { title: string }

export const Header = ({ title }: Props) => (
  <div className={classes.header}>
    {/* TODO(S0-03): the language switcher (LOCAL-0304) */}
    <div className={classes.switcher} />
    <h1 className={classes.title}>{title}</h1>
    <div className={classes.end}>
      <StreakPill />
    </div>
  </div>
)
