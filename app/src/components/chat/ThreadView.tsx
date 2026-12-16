import { ThreadPanel } from './ThreadPanel'

type Props = { conversationId: string }

export const ThreadView = ({ conversationId }: Props) => (
  <ThreadPanel conversationId={conversationId} />
)
