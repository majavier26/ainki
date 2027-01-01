import classes from './HomeHeader.module.css'
import { LanguageSwitcher } from './LanguageSwitcher'
import { StreakPill } from './StreakPill'

/**
 * The language switcher and the streak and XP pill. Only Home and Profile show it: Chats, News
 * and Cards open with their hero instead.
 */
export const HomeHeader = () => (
  <div className={classes.header}>
    <LanguageSwitcher />
    <StreakPill />
  </div>
)
