import { useSuspenseQuery } from '@tanstack/react-query'
import { threadQuery } from '../../api/queries/conversations'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { newTermsOf } from '../../domain/conversation'
import { RightColumn } from '../shell/RightColumn'
import { SaveNoteButton } from './SaveNoteButton'
import classes from './ChatAside.module.css'

type Props = { conversationId: string }

/**
 * The chat's right column from 1024px: the words this chat showed me for the first time. They
 * come from the thread (S1-02 fills them once a reply is glossed). Save makes a card of the
 * word with the meaning it had, with its first sentence as the example (S1-05). The cards-due
 * card joins with S2-01's queue.
 */
export const ChatAside = ({ conversationId }: Props) => {
  const { id: userLanguageId } = useCurrentLanguage()
  const { data: thread } = useSuspenseQuery(threadQuery(userLanguageId, conversationId))
  const terms = newTermsOf(thread)

  return (
    <RightColumn label="Details">
      <section className={classes.card} aria-labelledby="new-words-heading">
        <h2 id="new-words-heading" className={classes.heading}>
          New words in this chat
        </h2>
        {terms.length === 0 ? (
          <p className={classes.none}>Words you meet for the first time show here.</p>
        ) : (
          <ul className={classes.list}>
            {terms.map((term) => (
              <li key={`${term.lexemeId}:${term.senseId}`} className={classes.word}>
                <span className={classes.text}>
                  <span className={classes.label}>{term.label}</span>
                  <span className={classes.gloss}>{term.gloss}</span>
                </span>
                <SaveNoteButton
                  target={{
                    sentenceId: term.sentenceId,
                    lexemeId: term.lexemeId,
                    senseId: term.senseId,
                  }}
                  saved={thread.senses.get(term.senseId)?.saved ?? false}
                  label="Save"
                  userLanguageId={userLanguageId}
                  conversationId={conversationId}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
    </RightColumn>
  )
}
