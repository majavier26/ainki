import type { StartAction } from './HeroAction'
import classes from './InfoPage.module.css'
import { StartButton } from './StartButton'

type Props = {
  title: string
  /** Slid in: Start has scrolled under the top */
  shown: boolean
  /** Desktop only: a small Start on the right, in place of the round button */
  start?: StartAction
  ref?: React.Ref<HTMLElement>
}

const scrollToTop = () => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' })
}

/**
 * The title bar that slides in once the hero's Start scrolls away. While it's away it is inert:
 * hidden from screen readers and skipped by Tab. Tapping the title scrolls back to the top.
 */
export const CollapsedBar = ({ title, shown, start, ref }: Props) => (
  <header
    ref={ref}
    className={`${classes.bar} ${shown ? classes.shown : ''}`}
    inert={!shown}
    aria-hidden={!shown}
  >
    <button type="button" className={classes.barTitle} onClick={scrollToTop}>
      {title}
    </button>
    {start && <StartButton start={start} size="sm" />}
  </header>
)
