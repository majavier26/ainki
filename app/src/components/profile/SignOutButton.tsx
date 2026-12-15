import { Button } from '@mantine/core'
import { useSignOut } from '../../api/queries/me'

export const SignOutButton = () => {
  const signOut = useSignOut()
  return (
    <Button
      variant="light"
      color="red"
      size="md"
      loading={signOut.isPending}
      onClick={() => signOut.mutate()}
    >
      Sign out
    </Button>
  )
}
