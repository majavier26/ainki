import { queryOptions } from '@tanstack/react-query'
import { healthSchema } from '../schemas/health'
import { keys } from '../keys'

export const healthQuery = queryOptions({
  queryKey: keys.health(),
  queryFn: async () => {
    const res = await fetch('/api/health')
    if (!res.ok) throw new Error(`Health check failed with ${res.status}`)
    return healthSchema.parse(await res.json())
  },
})
