export type TabCounts = {
  chats: number
  practice: number
  news: number
}

export const useTabCounts = (): TabCounts => ({
  chats: 0, // TODO(S1): unread chat replies
  practice: 0, // TODO(S2): cards due for review
  news: 0, // TODO(S3): unread articles
})
