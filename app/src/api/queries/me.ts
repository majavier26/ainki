import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import type { Me } from '../../domain/user'
import { toMe } from '../adapters/me'
import { ApiError, apiFetch } from '../http'
import { keys } from '../keys'
import { meSchema } from '../schemas/me'

/** The signed-in user, or null when signed out. The one source of truth for auth state. */
export const meQuery = queryOptions({
  queryKey: keys.me(),
  queryFn: async ({ signal }): Promise<Me | null> => {
    try {
      return toMe(await apiFetch('/api/me', meSchema, { signal }))
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return null
      throw error
    }
  },
  staleTime: 5 * 60_000,
})

export type SignInInput = { email: string; password: string }
export type SignUpInput = SignInInput & { displayName: string; timezone: string }

export const useSignIn = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (input: SignInInput): Promise<Me> =>
      toMe(await apiFetch('/api/auth/sign-in', meSchema, { method: 'POST', json: input })),
    onSuccess: (me) => {
      queryClient.setQueryData(keys.me(), me)
    },
  })
}

export const useSignUp = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (input: SignUpInput): Promise<Me> =>
      toMe(
        await apiFetch('/api/auth/sign-up', meSchema, {
          method: 'POST',
          json: {
            email: input.email,
            password: input.password,
            display_name: input.displayName,
            timezone: input.timezone,
          },
        }),
      ),
    onSuccess: (me) => {
      queryClient.setQueryData(keys.me(), me)
    },
  })
}

export const useSignOut = () =>
  useMutation({
    mutationFn: () => apiFetch('/api/auth/sign-out', z.undefined(), { method: 'POST' }),
    onSuccess: () => {
      // A full load of /sign-in drops every cached query that belonged to this user. Clearing
      // the cache in place would first re-render the signed-in screens with no user.
      window.location.replace('/sign-in')
    },
  })

export type MeUpdate = { timezone?: string; displayName?: string }

export const useUpdateMe = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (input: MeUpdate): Promise<Me> =>
      toMe(
        await apiFetch('/api/me', meSchema, {
          method: 'PATCH',
          json: { timezone: input.timezone, display_name: input.displayName },
        }),
      ),
    onSuccess: (me) => {
      queryClient.setQueryData(keys.me(), me)
    },
  })
}
