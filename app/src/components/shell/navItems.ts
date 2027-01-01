import {
  IconCards,
  IconHome,
  IconMessageCircle,
  IconNews,
  IconTargetArrow,
  type Icon,
} from '@tabler/icons-react'
import type { TabCounts } from '../../api/queries/tabCounts'

export type NavItem = {
  to: '/' | '/chats' | '/practice' | '/news' | '/cards'
  label: string
  icon: Icon
  count: keyof TabCounts | null
  /** How the count is read out: "Practice, 14 due" */
  countWord: string
}

/** The main places, in order: the phone's tab bar and the desktop sidebar both list these. */
export const NAV_ITEMS: readonly NavItem[] = [
  { to: '/', label: 'Home', icon: IconHome, count: null, countWord: '' },
  { to: '/chats', label: 'Chats', icon: IconMessageCircle, count: 'chats', countWord: 'new' },
  {
    to: '/practice',
    label: 'Practice',
    icon: IconTargetArrow,
    count: 'practice',
    countWord: 'due',
  },
  { to: '/news', label: 'News', icon: IconNews, count: 'news', countWord: 'new' },
  { to: '/cards', label: 'Cards', icon: IconCards, count: null, countWord: '' },
]

/** The accessible name of a place with its count, or just its label when there's none */
export const navLabel = (item: NavItem, counts: TabCounts): string => {
  const n = item.count ? counts[item.count] : 0
  return n > 0 ? `${item.label}, ${n} ${item.countWord}` : item.label
}
