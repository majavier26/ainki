import { createFileRoute, redirect, useNavigate } from '@tanstack/react-router'
import { languagesQuery } from '../api/queries/languages'
import { meQuery } from '../api/queries/me'
import { CenteredScreen } from '../components/CenteredScreen'
import { LanguageLevelForm } from '../components/languages/LanguageLevelForm'

export const Route = createFileRoute('/welcome')({
  beforeLoad: async ({ context, location }) => {
    const me = await context.queryClient.ensureQueryData(meQuery)
    if (!me) throw redirect({ to: '/sign-in', search: { redirect: location.href } })
    if (me.currentLanguage) throw redirect({ to: '/' })
  },
  loader: ({ context }) => context.queryClient.ensureQueryData(languagesQuery),
  component: WelcomePage,
})

function WelcomePage() {
  const navigate = useNavigate()

  return (
    <CenteredScreen title="What are you learning?">
      <LanguageLevelForm
        takenCodes={[]}
        submitLabel="Start learning"
        onAdded={() => void navigate({ to: '/' })}
      />
    </CenteredScreen>
  )
}
