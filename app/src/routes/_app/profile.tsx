import { Center, Loader } from '@mantine/core'
import { createFileRoute } from '@tanstack/react-router'
import { userLanguagesQuery } from '../../api/queries/languages'
import { ProfileView } from '../../components/profile/ProfileView'

export const Route = createFileRoute('/_app/profile')({
  staticData: { title: 'Profile' },
  loader: ({ context }) => context.queryClient.ensureQueryData(userLanguagesQuery),
  pendingComponent: ProfileSkeleton,
  component: ProfilePage,
})

function ProfileSkeleton() {
  return (
    <Center py="xl">
      <Loader />
    </Center>
  )
}

function ProfilePage() {
  return <ProfileView />
}
