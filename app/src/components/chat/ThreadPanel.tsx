import { useSuspenseQuery } from '@tanstack/react-query'
import { threadQuery } from '../../api/queries/conversations'
import { useMarkExplained } from '../../api/queries/corrections'
import { useCurrentLanguage, useSetGlossView } from '../../api/queries/currentLanguage'
import { useSendMessage } from '../../api/queries/sendMessage'
import { noteOf } from '../../domain/bubble'
import { retryableMessage } from '../../domain/conversation'
import classes from './Chat.module.css'
import { Composer } from './Composer'
import { MessageList } from './MessageList'
import { SaveNoteButton } from './SaveNoteButton'
import type { BubbleActions } from './SentenceText'
import { ThreadHeader } from './ThreadHeader'

type Props = { conversationId: string }

export const ThreadPanel = ({ conversationId }: Props) => {
  const { id: userLanguageId, code, name, glossView } = useCurrentLanguage()
  const setGlossView = useSetGlossView()
  const { data: thread } = useSuspenseQuery(threadQuery(userLanguageId, conversationId))
  const { sending, replyText, error, send, retry } = useSendMessage(userLanguageId, conversationId)
  const markExplained = useMarkExplained(userLanguageId, conversationId)
  const retryable = retryableMessage(thread, sending)
  // A reply this tab didn't start (it was closed mid-reply) shows as dots until it's saved
  const shownReply = replyText ?? (thread.replying ? '' : null)
  // Add to cards: the tapped word's meaning, or the idiom's. A word with no meaning gets none
  const bubbleActions: BubbleActions = ({ sentence, groupId, word }) => {
    const target = noteOf(sentence, groupId, word)
    return (
      target && (
        <SaveNoteButton
          target={target}
          saved={thread.senses.get(target.senseId)?.saved ?? false}
          label="Add to cards"
          userLanguageId={userLanguageId}
          conversationId={conversationId}
        />
      )
    )
  }

  return (
    <div className={classes.thread}>
      <ThreadHeader
        title={thread.title}
        languageName={name}
        glossView={glossView}
        onGlossView={(view) => setGlossView.mutate({ userLanguageId, glossView: view })}
      />
      <MessageList
        messages={thread.messages}
        senses={thread.senses}
        view={glossView}
        replyText={shownReply}
        retryable={retryable}
        error={retryable ? error : null}
        onRetry={(message) => void retry(message)}
        lang={code}
        languageName={name}
        bubbleActions={bubbleActions}
        onExplained={markExplained}
      />
      <Composer
        sending={sending}
        error={retryable ? null : error}
        onSend={send}
        lang={code}
        languageName={name}
      />
    </div>
  )
}
