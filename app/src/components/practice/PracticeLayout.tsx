import { IconX } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import classes from './PracticeLayout.module.css'

type Progress = { done: number; total: number }

type Props = {
  /** How far through the session I am; left out before a session starts */
  progress?: Progress
  /** The exercise */
  children: ReactNode
  /** The bottom bar: Skip, a key hint (desktop only) and Check. Replaced by `result` once shown. */
  footer?: ReactNode
  /** The result band, shown after Check in place of the footer */
  result?: ReactNode
}

/**
 * The focused practice screen, the same at both sizes: End practice and the progress on top, the
 * exercise in a centred column, and a bottom bar, or the result band after Check. The practice
 * route is full screen, so there's no sidebar or tab bar around it.
 */
export const PracticeLayout = ({ progress, children, footer, result }: Props) => (
  <div className={classes.root}>
    <header className={`${classes.row} ${classes.header}`}>
      <Link to="/" className={classes.end} aria-label="End practice">
        <IconX size={20} aria-hidden />
      </Link>
      {progress && (
        <>
          <div
            role="progressbar"
            aria-label="Practice progress"
            aria-valuemin={0}
            aria-valuemax={progress.total}
            aria-valuenow={progress.done}
            className={classes.track}
          >
            <i
              className={classes.fill}
              style={{ width: `${progress.total ? (progress.done / progress.total) * 100 : 0}%` }}
            />
          </div>
          <span className={classes.count}>
            {progress.done} / {progress.total}
          </span>
        </>
      )}
    </header>
    <div className={classes.column}>{children}</div>
    {result ??
      (footer && (
        <footer className={classes.footer}>
          <div className={classes.row}>{footer}</div>
        </footer>
      ))}
  </div>
)

/** A key hint in the bottom bar, such as "Press 1 to 4 to choose". Hidden below 1024px. */
export const KeyHint = ({ children }: { children: ReactNode }) => (
  <span className={classes.hint}>{children}</span>
)

type ResultProps = {
  tone: 'right' | 'wrong'
  title: string
  /** The answer, the sentence and its translation */
  children?: ReactNode
  /** Continue, and anything else the result offers */
  actions: ReactNode
}

/** The full-width band after Check: lavender when right, pink when wrong. Announced politely. */
export const ResultBand = ({ tone, title, children, actions }: ResultProps) => (
  <section className={classes.band} data-tone={tone} aria-live="polite">
    <div className={classes.row}>
      <div className={classes.bandText}>
        <h2 className={classes.bandTitle}>{title}</h2>
        {children}
      </div>
      <div className={classes.bandActions}>{actions}</div>
    </div>
  </section>
)
