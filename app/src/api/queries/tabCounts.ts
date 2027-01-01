import { useReviewSummary } from './review'

export type TabCounts = {
  chats: number
  practice: number
  news: number
}

export const useTabCounts = (): TabCounts => ({
  chats: 0, // TODO(S1): unread chat replies
  // Cards due now plus today's new cards (S2-01)
  practice: useReviewSummary()?.total ?? 0,
  news: 0, // TODO(S3): unread articles
})
