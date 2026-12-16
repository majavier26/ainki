import { createFileRoute, redirect } from '@tanstack/react-router'
import { meQuery } from '../api/queries/me'
import { Shell } from '../components/shell/Shell'
import { where } from '../domain/routing'
import { useSyncTimezone } from '../hooks/useSyncTimezone'

export const Route = createFileRoute('/_app')({
  beforeLoad: async ({ context, location }) => {
    const me = await context.queryClient.ensureQueryData(meQuery)
    const to = where(me)
    if (to === '/sign-in') throw redirect({ to, search: { redirect: location.href } })
    if (to === '/welcome') throw redirect({ to })
  },
  component: AppLayout,
})

function AppLayout() {
  useSyncTimezone()
  return <Shell />
}
