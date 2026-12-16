import { useMutation, useQueryClient, useSuspenseQuery } from '@tanstack/react-query'
import type { CurrentLanguage, Me } from '../../domain/user'
import { toMe } from '../adapters/me'
import { apiFetch } from '../http'
import { keys } from '../keys'
import { meSchema } from '../schemas/me'
import { meQuery } from './me'

/**
 * The language I'm studying now: the one place screens read it from. Only for routes inside
 * the signed-in layout, whose guard guarantees a current language.
 */
export const useCurrentLanguage = (): CurrentLanguage => {
  const { data: me } = useSuspenseQuery(meQuery)
  if (!me?.currentLanguage) throw new Error('useCurrentLanguage needs a current language')
  return me.currentLanguage
}

/** Switches the current language. Language-scoped keys include its id, so they refetch. */
export const useMakeCurrent = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (userLanguageId: string): Promise<Me> =>
      toMe(
        await apiFetch(`/api/user-languages/${userLanguageId}/make-current`, meSchema, {
          method: 'POST',
        }),
      ),
    onSuccess: async (me) => {
      queryClient.setQueryData(keys.me(), me)
      await queryClient.invalidateQueries({ queryKey: keys.userLanguages() })
    },
  })
}
