import {
  IconCards,
  IconHome,
  IconMessageCircle,
  IconNews,
  IconTargetArrow,
  type Icon,
} from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import { useTabCounts, type TabCounts } from '../../api/queries/tabCounts'
import { TabBadge } from './TabBadge'
import classes from './TabBar.module.css'

type Tab = {
  to: '/' | '/chats' | '/practice' | '/news' | '/cards'
  label: string
  icon: Icon
  count: keyof TabCounts | null
}

const TABS: readonly Tab[] = [
  { to: '/', label: 'Home', icon: IconHome, count: null },
  { to: '/chats', label: 'Chats', icon: IconMessageCircle, count: 'chats' },
  { to: '/practice', label: 'Practice', icon: IconTargetArrow, count: 'practice' },
  { to: '/news', label: 'News', icon: IconNews, count: 'news' },
  { to: '/cards', label: 'Cards', icon: IconCards, count: null },
]

export const TabBar = () => {
  const counts = useTabCounts()

  return (
    <nav aria-label="Main" className={classes.bar}>
      {TABS.map(({ to, label, icon: TabIcon, count }) => (
        <Link
          key={to}
          to={to}
          className={classes.tab}
          activeOptions={{ exact: to === '/' }}
          activeProps={{ 'aria-current': 'page' }}
        >
          <TabIcon size={24} stroke={1.75} aria-hidden />
          <span>{label}</span>
          {count && <TabBadge count={counts[count]} />}
        </Link>
      ))}
    </nav>
  )
}
