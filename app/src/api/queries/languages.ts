import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import type { Language, UserLanguage } from '../../domain/language'
import type { Cefr } from '../../domain/user'
import { toLanguage, toUserLanguage } from '../adapters/language'
import { apiFetch } from '../http'
import { keys } from '../keys'
import { languageSchema, userLanguageSchema } from '../schemas/language'

/** The seeded languages anyone can learn. */
export const languagesQuery = queryOptions({
  queryKey: keys.languages(),
  queryFn: async ({ signal }): Promise<Language[]> =>
    (await apiFetch('/api/languages', z.array(languageSchema), { signal })).map((row): Language =>
      toLanguage(row),
    ),
  staleTime: Infinity,
})

/** The languages I study, the current one first. */
export const userLanguagesQuery = queryOptions({
  queryKey: keys.userLanguages(),
  queryFn: async ({ signal }): Promise<UserLanguage[]> =>
    (await apiFetch('/api/user-languages', z.array(userLanguageSchema), { signal })).map(
      (row): UserLanguage => toUserLanguage(row),
    ),
})

export type AddLanguageInput = { code: string; level: Cefr }

/** Adds a language. The API makes it current in the same transaction. */
export const useAddLanguage = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (input: AddLanguageInput): Promise<UserLanguage> =>
      toUserLanguage(
        await apiFetch('/api/user-languages', userLanguageSchema, {
          method: 'POST',
          json: { language_code: input.code, level: input.level },
        }),
      ),
    onSuccess: async () => {
      // refetchType 'all': the route guard reads me from the cache, even with no observer
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: keys.me(), refetchType: 'all' }),
        queryClient.invalidateQueries({ queryKey: keys.userLanguages(), refetchType: 'all' }),
      ])
    },
  })
}
