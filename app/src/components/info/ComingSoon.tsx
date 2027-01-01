import classes from './InfoPage.module.css'

type Props = {
  /** What the tab will hold */
  body: string
  /** The sprint that builds it, such as 'Sprint 1' */
  arrives: string
}

/** Under an info page's hero until its sprint lands. */
export const ComingSoon = ({ body, arrives }: Props) => (
  <section className={classes.soon}>
    <p className={classes.soonBody}>{body}</p>
    <p className={classes.soonWhen}>Arrives in {arrives}</p>
  </section>
)
