import { useSuspenseQuery } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import { meQuery, useUpdateMe } from '../api/queries/me'

const deviceTimezone = (): string => Intl.DateTimeFormat().resolvedOptions().timeZone

/**
 * Keeps users.timezone in step with the device, so streaks roll over at local midnight.
 * One of the few justified effects: it syncs with something outside React.
 */
export const useSyncTimezone = (): void => {
  const { data: me } = useSuspenseQuery(meQuery)
  const { mutate: updateMe } = useUpdateMe()
  // The zone we last tried to send. Stops a failed PATCH from retrying in a loop
  const attempted = useRef<string | null>(null)
  const savedTimezone = me?.timezone

  useEffect(() => {
    if (savedTimezone === undefined) return
    const device = deviceTimezone()
    if (device === savedTimezone || attempted.current === device) return
    attempted.current = device
    updateMe({ timezone: device })
  }, [savedTimezone, updateMe])
}
