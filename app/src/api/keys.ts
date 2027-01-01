// Query key factories. Keys for data that belongs to one language include its userLanguageId,
// so switching language refetches them without a blanket invalidate.
export const keys = {
  health: () => ['health'] as const,
  me: () => ['me'] as const,
  languages: () => ['languages'] as const,
  userLanguages: () => ['user-languages'] as const,
  conversations: (userLanguageId: string) => ['conversations', userLanguageId] as const,
  thread: (userLanguageId: string, conversationId: string) =>
    ['conversations', userLanguageId, conversationId] as const,
  reviewSummary: (userLanguageId: string) => ['review-summary', userLanguageId] as const,
}
