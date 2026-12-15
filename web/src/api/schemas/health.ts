import { z } from 'zod'

export const healthSchema = z.strictObject({
  status: z.literal('ok'),
  db: z.literal('ok'),
})

export type HealthRow = z.infer<typeof healthSchema>
