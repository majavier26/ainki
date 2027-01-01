import type { Icon } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import type { StartAction } from './HeroAction'
import classes from './InfoPage.module.css'

type Props = {
  start: StartAction
  icon: Icon
  /** Shown once Start has scrolled away; inert until then */
  shown: boolean
}

const spoken = (start: StartAction): string =>
  start.xp ? `${start.label}, plus ${start.xp} XP` : start.label

/** The round Start button above the tab bar, for when the hero's Start has scrolled away. */
export const ActionFab = ({ start, icon: FabIcon, shown }: Props) => {
  const className = `${classes.fab} ${shown ? classes.shown : ''}`
  const icon = <FabIcon size={26} stroke={2} aria-hidden />

  return start.kind === 'link' ? (
    <Link
      to={start.to}
      className={className}
      aria-label={spoken(start)}
      inert={!shown}
      aria-hidden={!shown}
    >
      {icon}
    </Link>
  ) : (
    <button
      type="button"
      className={className}
      onClick={start.onClick}
      disabled={start.disabled || start.loading}
      aria-label={spoken(start)}
      inert={!shown}
      aria-hidden={!shown}
    >
      {icon}
    </button>
  )
}
