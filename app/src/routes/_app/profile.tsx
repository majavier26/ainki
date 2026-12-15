import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_app/profile')({
  staticData: { title: 'Profile' },
  component: ProfilePage,
})

// TODO(S0-03): show the display name, email, languages with their levels, and Sign out
function ProfilePage() {
  return null
}
