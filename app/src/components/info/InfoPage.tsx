import type { Icon } from '@tabler/icons-react'
import { useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { isAbove, useIntersection } from '../../hooks/useIntersection'
import { useIsDesktop } from '../../hooks/useIsDesktop'
import { ActionFab } from './ActionFab'
import { CollapsedBar } from './CollapsedBar'
import { HeroAction, type StartAction, type Tone } from './HeroAction'
import classes from './InfoPage.module.css'

type Props = {
  title: string
  line: string
  tone: Tone
  icon: Icon
  start?: StartAction
  /** The round button's icon, when it differs from the hero's */
  fabIcon?: Icon
  children?: ReactNode
}

/** The bar's height before it's measured: 8 + 44 + 8, plus its border */
const DEFAULT_BAR_HEIGHT = 61

/**
 * The layout every info page shares (Chats, News, Cards): the hero, then the page. Once Start
 * scrolls under the top, a title bar slides in and Start becomes a round button above the tab
 * bar (from 1024px, a small Start in the bar instead); scrolling back up reverses it. A page with no Start (nothing to start yet) never collapses.
 */
export const InfoPage = ({ title, line, tone, icon, start, fabIcon, children }: Props) => {
  const isDesktop = useIsDesktop()
  const bar = useRef<HTMLElement>(null)
  const [barHeight, setBarHeight] = useState(DEFAULT_BAR_HEIGHT)
  // The margin is the bar's height, so the round button appears exactly as Start goes under it
  const { ref: startRef, entry } = useIntersection<HTMLElement>(`-${barHeight}px 0px 0px 0px`)
  const collapsed = isAbove(entry)

  // Measured again when the layout changes size: the desktop bar is a different height
  useLayoutEffect(() => {
    if (bar.current?.offsetHeight) setBarHeight(bar.current.offsetHeight)
  }, [isDesktop])

  return (
    <div className={classes.page}>
      <HeroAction
        title={title}
        line={line}
        tone={tone}
        icon={icon}
        start={start}
        startRef={startRef}
      />
      {children}
      {/* From 1024px Start moves into the bar; below, it becomes the round button */}
      <CollapsedBar
        ref={bar}
        title={title}
        shown={collapsed}
        start={isDesktop ? start : undefined}
      />
      {start && !isDesktop && <ActionFab start={start} icon={fabIcon ?? icon} shown={collapsed} />}
    </div>
  )
}
