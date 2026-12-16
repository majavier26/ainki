import { Stack, Text } from '@mantine/core'
import { useSuspenseQuery } from '@tanstack/react-query'
import { meQuery } from '../../api/queries/me'
import classes from './Profile.module.css'

export const AccountPanel = () => {
  const { data: me } = useSuspenseQuery(meQuery)
  if (!me) return null

  return (
    <section className={classes.panel} aria-labelledby="account-heading">
      <h2 id="account-heading" className={classes.heading}>
        Account
      </h2>
      <Stack gap={2}>
        <Text fw={700} size="lg">
          {me.displayName}
        </Text>
        <Text c="var(--muted)">{me.email}</Text>
      </Stack>
    </section>
  )
}
