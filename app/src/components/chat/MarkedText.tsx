import type { TextPiece } from '../../domain/correction'
import classes from './MarkedText.module.css'

type Props = {
  pieces: TextPiece[]
  /** How a marked piece shows: bold in the better version, highlighted in what I wrote */
  mark: 'strong' | 'mark'
}

/** A text cut into pieces by the server's positions. A gap is where a missing word goes */
export const MarkedText = ({ pieces, mark }: Props) => (
  <>
    {pieces.map((piece, index) => {
      switch (piece.kind) {
        case 'plain':
          return <span key={index}>{piece.text}</span>
        case 'marked':
          return mark === 'strong' ? (
            <strong key={index}>{piece.text}</strong>
          ) : (
            <mark key={index} className={classes.mark}>
              {piece.text}
            </mark>
          )
        case 'gap':
          return (
            <span key={index} className={classes.gap} role="img" aria-label="missing word">
              ‸
            </span>
          )
      }
    })}
  </>
)
