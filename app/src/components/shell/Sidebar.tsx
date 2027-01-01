import { IconUser } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import { useTabCounts } from '../../api/queries/tabCounts'
import { LanguageSwitcher } from './LanguageSwitcher'
import { NAV_ITEMS, navLabel } from './navItems'
import classes from './Sidebar.module.css'

/** From 1024px, in place of the tab bar: the language switcher, the places, and Profile. */
export const Sidebar = () => {
  const counts = useTabCounts()

  return (
    <div className={classes.sidebar}>
      <div className={classes.switcher}>
        <LanguageSwitcher />
      </div>
      <nav aria-label="Main" className={classes.nav}>
        {NAV_ITEMS.map((item) => {
          const n = item.count ? counts[item.count] : 0
          return (
            <Link
              key={item.to}
              to={item.to}
              className={classes.item}
              activeOptions={{ exact: item.to === '/' }}
              activeProps={{ 'aria-current': 'page' }}
              aria-label={navLabel(item, counts)}
            >
              <item.icon size={17} stroke={2} aria-hidden />
              <span>{item.label}</span>
              {n > 0 && (
                <span className={classes.count} aria-hidden>
                  {n > 99 ? '99+' : n}
                </span>
              )}
            </Link>
          )
        })}
      </nav>
      <Link
        to="/profile"
        className={`${classes.item} ${classes.profile}`}
        activeProps={{ 'aria-current': 'page' }}
      >
        <IconUser size={17} stroke={2} aria-hidden />
        <span>Profile</span>
      </Link>
    </div>
  )
}
