import { AppShell } from '@mantine/core'
import type { ReactNode } from 'react'
import { useIsDesktop } from '../../hooks/useIsDesktop'
import classes from './RightColumn.module.css'

type Props = { label: string; children: ReactNode }

/**
 * A route's right column, from 1024px. The route renders it, so the column's data stays in that
 * route; its staticData sets `aside: true` so the layout keeps room. Below 1024px it renders
 * nothing.
 */
export const RightColumn = ({ label, children }: Props) => {
  const isDesktop = useIsDesktop()
  if (!isDesktop) return null
  return (
    <AppShell.Aside className={classes.aside} aria-label={label}>
      {children}
    </AppShell.Aside>
  )
}
