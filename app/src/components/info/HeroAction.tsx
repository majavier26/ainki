import type { Icon } from '@tabler/icons-react'
import type { Ref } from 'react'
import classes from './HeroAction.module.css'
import { StartButton } from './StartButton'

/** The colour of each area: practice orange, chats purple, news pink */
export type Tone = 'chats' | 'news' | 'practice'

/** What Start does: open a page, or run something here */
export type StartAction =
  | { kind: 'link'; label: string; to: '/practice' | '/chats' | '/news' | '/cards'; xp?: number }
  | {
      kind: 'button'
      label: string
      onClick: () => void
      xp?: number
      disabled?: boolean
      /** The action is running: Start shows a loader and can't be pressed again */
      loading?: boolean
    }

type Props = {
  title: string
  /** One line under the title */
  line: string
  tone: Tone
  icon: Icon
  /** Left out when there's nothing to start yet */
  start?: StartAction
  /** The Start button, which the collapsed bar watches (LOCAL-2803) */
  startRef?: Ref<HTMLElement>
}

/**
 * The top of an info page: a title, one line, a coloured circle and Start. On the phone Start
 * spans the width below; from 1024px it sits under the text at its own width, with the circle
 * on the right. One layout, placed by CSS grid.
 */
export const HeroAction = ({ title, line, tone, icon: ToneIcon, start, startRef }: Props) => (
  <>
    <section className={classes.hero} aria-labelledby="hero-title">
      <div className={classes.text}>
        <h1 id="hero-title" className={classes.title}>
          {title}
        </h1>
        <p className={classes.line}>{line}</p>
      </div>
      <span className={`${classes.mark} ${classes[tone]}`} aria-hidden>
        <ToneIcon className={classes.markIcon} stroke={1.75} />
      </span>
      {start && <StartButton start={start} size="lg" className={classes.start} ref={startRef} />}
    </section>
    <div className={classes.divider} aria-hidden />
  </>
)
