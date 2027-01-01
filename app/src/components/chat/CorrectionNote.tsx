import { Button } from '@mantine/core'
import { IconSparkles } from '@tabler/icons-react'
import type { Correction } from '../../domain/correction'
import { betterPieces } from '../../domain/correction'
import classes from './CorrectionNote.module.css'
import { MarkedText } from './MarkedText'

type Props = {
  correction: Correction
  lang: string
  onExplain: () => void
}

/** Under my message: the more natural version with its changes in bold, and Explain my mistake */
export const CorrectionNote = ({ correction, lang, onExplain }: Props) => (
  <div className={classes.note}>
    <p className={classes.better}>
      <span className={classes.label}>More natural: </span>
      <span lang={lang}>
        <MarkedText pieces={betterPieces(correction)} mark="strong" />
      </span>
    </p>
    <Button
      className={classes.chip}
      variant="default"
      size="compact-sm"
      radius="xl"
      leftSection={<IconSparkles size={14} aria-hidden />}
      onClick={onExplain}
    >
      Explain my mistake
    </Button>
  </div>
)
