import { createFileRoute } from '@tanstack/react-router'
import { Shell } from '../components/shell/Shell'

export const Route = createFileRoute('/_app')({
  // TODO(S0-03): ensureQueryData(meQuery) and redirect according to where(me). Lets everyone in.
  beforeLoad: () => undefined,
  component: AppLayout,
})

function AppLayout() {
  return <Shell />
}
