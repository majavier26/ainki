import type { ReactNode } from 'react'
import classes from './CenteredScreen.module.css'

type Props = { title: string; children: ReactNode }

/** A full-page card for screens outside the app shell: sign in and Welcome. */
export const CenteredScreen = ({ title, children }: Props) => (
  <main className={classes.screen}>
    <section className={classes.card}>
      <h1 className={classes.title}>{title}</h1>
      {children}
    </section>
  </main>
)
