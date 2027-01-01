import { ChatAside } from './ChatAside'
import { ThreadPanel } from './ThreadPanel'

type Props = { conversationId: string }

/** The chat: the thread, and from 1024px its right column of new words. */
export const ThreadView = ({ conversationId }: Props) => (
  <>
    <ThreadPanel conversationId={conversationId} />
    <ChatAside conversationId={conversationId} />
  </>
)
