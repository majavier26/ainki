import classes from './Chat.module.css'

type Props = {
  /** The reply so far. Empty before its first piece, which shows three dots */
  text: string
  lang: string
}

/** Claude's reply while it's written. Never drawn empty: dots stand in until the first piece. */
export const ReplyBubble = ({ text, lang }: Props) =>
  text === '' ? (
    <div
      className={`${classes.bubble} ${classes.partner}`}
      role="status"
      aria-label="Claude is writing"
    >
      <span className={classes.dots} aria-hidden>
        <span />
        <span />
        <span />
      </span>
    </div>
  ) : (
    <p className={`${classes.bubble} ${classes.partner}`} lang={lang} aria-busy>
      {text}
      <span className={classes.caret} aria-hidden />
    </p>
  )
