import classes from './Header.module.css'
import { LanguageSwitcher } from './LanguageSwitcher'
import { StreakPill } from './StreakPill'

type Props = { title: string }

export const Header = ({ title }: Props) => (
  <div className={classes.header}>
    <div className={classes.start}>
      <LanguageSwitcher />
    </div>
    <h1 className={classes.title}>{title}</h1>
    <div className={classes.end}>
      <StreakPill />
    </div>
  </div>
)
