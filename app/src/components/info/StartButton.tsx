import { Button, type MantineSize } from '@mantine/core'
import { Link } from '@tanstack/react-router'
import type { Ref } from 'react'
import type { StartAction } from './HeroAction'
import classes from './HeroAction.module.css'

type Props = {
  start: StartAction
  size: MantineSize
  className?: string
  ref?: Ref<HTMLElement>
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

/** Start as a link or a button, with its XP: the hero's, and the small one in the desktop bar. */
export const StartButton = ({ start, size, className, ref }: Props) =>
  start.kind === 'link' ? (
    <Button
      component={Link}
      to={start.to}
      ref={ref as Ref<HTMLAnchorElement>}
      className={className}
      size={size}
      radius="xl"
    >
      <StartLabel start={start} />
    </Button>
  ) : (
    <Button
      ref={ref as Ref<HTMLButtonElement>}
      onClick={start.onClick}
      disabled={start.disabled}
      loading={start.loading}
      className={className}
      size={size}
      radius="xl"
    >
      <StartLabel start={start} />
    </Button>
  )
