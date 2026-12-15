import { createFileRoute, redirect, useRouter } from '@tanstack/react-router'
import { z } from 'zod'
import { meQuery } from '../api/queries/me'
import { AuthPanel } from '../components/auth/AuthPanel'
import { CenteredScreen } from '../components/CenteredScreen'
import { safeRedirect } from '../domain/routing'

const searchSchema = z.object({
  redirect: z.string().optional().catch(undefined),
})

export const Route = createFileRoute('/sign-in')({
  validateSearch: searchSchema,
  beforeLoad: async ({ context }) => {
    const me = await context.queryClient.ensureQueryData(meQuery)
    if (me) throw redirect({ to: '/' })
  },
  component: SignInPage,
})

function SignInPage() {
  const { redirect: target } = Route.useSearch()
  const router = useRouter()

  return (
    <CenteredScreen title="Language app">
      <AuthPanel onSignedIn={() => void router.navigate({ href: safeRedirect(target) })} />
    </CenteredScreen>
  )
}
