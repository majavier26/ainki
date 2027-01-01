import { Button } from '@mantine/core'
import type { Icon } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import type { Ref } from 'react'
import classes from './HeroAction.module.css'

/** The colour of each area: practice orange, chats purple, news pink */
export type Tone = 'chats' | 'news' | 'practice'

/** What Start does: open a page, or run something here */
export type StartAction =
  | { kind: 'link'; label: string; to: '/practice' | '/chats' | '/news' | '/cards'; xp?: number }
  | { kind: 'button'; label: string; onClick: () => void; xp?: number; disabled?: boolean }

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

const StartLabel = ({ start }: { start: StartAction }) => (
  <>
    {start.label}
    {start.xp ? (
      <>
        {' '}
        <span className={classes.xp}>· +{start.xp} XP</span>
      </>
    ) : null}
  </>
)

/** The top of an info page: a title, one line, a coloured circle and Start. */
export const HeroAction = ({ title, line, tone, icon: ToneIcon, start, startRef }: Props) => (
  <>
    <section className={classes.hero} aria-labelledby="hero-title">
      <div className={classes.row}>
        <div className={classes.text}>
          <h1 id="hero-title" className={classes.title}>
            {title}
          </h1>
          <p className={classes.line}>{line}</p>
        </div>
        <span className={`${classes.mark} ${classes[tone]}`} aria-hidden>
          <ToneIcon className={classes.markIcon} stroke={1.75} />
        </span>
      </div>
      {start?.kind === 'link' && (
        <Button
          component={Link}
          to={start.to}
          ref={startRef as Ref<HTMLAnchorElement>}
          className={classes.start}
          size="lg"
          radius="xl"
          fullWidth
        >
          <StartLabel start={start} />
        </Button>
      )}
      {start?.kind === 'button' && (
        <Button
          ref={startRef as Ref<HTMLButtonElement>}
          onClick={start.onClick}
          disabled={start.disabled}
          className={classes.start}
          size="lg"
          radius="xl"
          fullWidth
        >
          <StartLabel start={start} />
        </Button>
      )}
    </section>
    <div className={classes.divider} aria-hidden />
  </>
)
