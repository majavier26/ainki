import { IconCards } from '@tabler/icons-react'
import { useReviewSummary } from '../../api/queries/review'
import { gapLabel, type ReviewSummary } from '../../domain/review'
import { StartButton } from '../info/StartButton'
import classes from './PracticeCard.module.css'

const cardsDue = (total: number): string => (total === 1 ? '1 card due' : `${total} cards due`)

/** "14 to review · 10 new", leaving out a part that's 0 */
const dueLine = ({ due, new: fresh }: ReviewSummary): string =>
  [due > 0 && `${due} to review`, fresh > 0 && `${fresh} new`].filter(Boolean).join(' · ')

const waitLine = (nextDueAt: Date | null): string =>
  nextDueAt ? `Next card in ${gapLabel(nextDueAt.getTime() - Date.now())}` : 'Nothing scheduled yet'

/**
 * Home's Practice card: how many cards are due, and Start. Nothing shows while the summary loads,
 * so it never flashes "Nothing scheduled yet".
 */
export const PracticeCard = () => {
  const summary = useReviewSummary()
  if (!summary) return null
  const due = summary.total > 0
  return (
    <section className={classes.card} aria-labelledby="practice-card-title">
      <span className={classes.mark} aria-hidden>
        <IconCards className={classes.markIcon} stroke={1.75} />
      </span>
      <div className={classes.text}>
        <h2 id="practice-card-title" className={classes.title}>
          {due ? cardsDue(summary.total) : 'Nothing due right now'}
        </h2>
        <p className={classes.line}>{due ? dueLine(summary) : waitLine(summary.nextDueAt)}</p>
      </div>
      {due && (
        <StartButton
          start={{ kind: 'link', label: 'Start', to: '/practice' }}
          size="md"
          className={classes.start}
        />
      )}
    </section>
  )
}
