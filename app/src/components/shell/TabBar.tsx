import { Link } from '@tanstack/react-router'
import { useTabCounts } from '../../api/queries/tabCounts'
import { NAV_ITEMS, navLabel } from './navItems'
import { TabBadge } from './TabBadge'
import classes from './TabBar.module.css'

export const TabBar = () => {
  const counts = useTabCounts()

  return (
    <nav aria-label="Main" className={classes.bar}>
      {NAV_ITEMS.map((item) => {
        const { to, label, icon: TabIcon, count } = item
        return (
          <Link
            key={to}
            to={to}
            aria-label={navLabel(item, counts)}
            className={classes.tab}
            activeOptions={{ exact: to === '/' }}
            activeProps={{ 'aria-current': 'page' }}
          >
            <TabIcon size={24} stroke={1.75} aria-hidden />
            <span>{label}</span>
            {count && <TabBadge count={counts[count]} />}
          </Link>
        )
      })}
    </nav>
  )
}
