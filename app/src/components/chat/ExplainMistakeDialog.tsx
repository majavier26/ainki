import { Text } from '@mantine/core'
import type { LearnerMessage } from '../../domain/conversation'
import type { CorrectionItem } from '../../domain/correction'
import { betterPieces, originalPieces } from '../../domain/correction'
import { ResponsiveDialog } from '../dialog/ResponsiveDialog'
import classes from './ExplainMistakeDialog.module.css'
import { MarkedText } from './MarkedText'

type Props = {
  /** The corrected message, or null when the dialog is closed */
  message: LearnerMessage | null
  lang: string
  onClose: () => void
}

/** The change itself: "que visito → visitar", "add …" or "remove …" */
const ChangeLine = ({ item, lang }: { item: CorrectionItem; lang: string }) => {
  switch (item.operation) {
    case 'replaced':
      return (
        <p className={classes.change}>
          <span lang={lang}>{item.original}</span> → <strong lang={lang}>{item.replacement}</strong>
        </p>
      )
    case 'missing':
      return (
        <p className={classes.change}>
          <strong>add</strong> <span lang={lang}>{item.replacement}</span>
        </p>
      )
    case 'unnecessary':
      return (
        <p className={classes.change}>
          <strong>remove</strong> <span lang={lang}>{item.original}</span>
        </p>
      )
  }
}

/**
 * Explain my mistake: what I wrote with each change marked, the better version with its changes
 * in bold, then one row per change with its topic, rule and note. A bottom sheet on the phone, a
 * centred dialog from 1024px. The positions come from the server: no diffing here.
 */
export const ExplainMistakeDialog = ({ message, lang, onClose }: Props) => {
  const correction = message?.correction
  return (
    <ResponsiveDialog opened={Boolean(correction)} onClose={onClose} title="Explain my mistake">
      {message && correction && (
        <div className={classes.body}>
          <section>
            <Text className={classes.label}>You wrote</Text>
            <p className={classes.text} lang={lang} data-testid="original">
              <MarkedText pieces={originalPieces(message.body, correction)} mark="mark" />
            </p>
          </section>
          <section>
            <Text className={classes.label}>More natural</Text>
            <p className={classes.text} lang={lang} data-testid="better">
              <MarkedText pieces={betterPieces(correction)} mark="strong" />
            </p>
          </section>
          <ul className={classes.items}>
            {correction.items.map((item) => (
              <li key={`${item.start}-${item.betterStart}`} className={classes.item}>
                <ChangeLine item={item} lang={lang} />
                {item.topic && item.rule && (
                  <p className={classes.rule}>
                    {item.topic} · {item.rule}
                  </p>
                )}
                <p className={classes.note}>{item.note}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </ResponsiveDialog>
  )
}
