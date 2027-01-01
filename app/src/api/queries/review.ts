import { queryOptions, useQuery } from '@tanstack/react-query'
import type { ReviewSummary } from '../../domain/review'
import { toReviewSummary } from '../adapters/review'
import { apiFetch } from '../http'
import { keys } from '../keys'
import { reviewSummarySchema } from '../schemas/review'
import { meQuery } from './me'

export const reviewSummaryQuery = (userLanguageId: string) =>
  queryOptions({
    queryKey: keys.reviewSummary(userLanguageId),
    queryFn: async ({ signal }): Promise<ReviewSummary> =>
      toReviewSummary(await apiFetch('/api/review/summary', reviewSummarySchema, { signal })),
    staleTime: 60_000,
    refetchOnWindowFocus: true,
  })

/**
 * The current language's review summary, or undefined while it loads or before a language is
 * picked. Not a suspense query: the tab bar shows 0 until it arrives.
 */
export const useReviewSummary = (): ReviewSummary | undefined => {
  const { data: me } = useQuery(meQuery)
  const userLanguageId = me?.currentLanguage?.id
  const { data } = useQuery({
    ...reviewSummaryQuery(userLanguageId ?? ''),
    enabled: userLanguageId !== undefined,
  })
  return data
}
