import { z } from 'zod'

// GET /api/review/summary (S2-01): the one count Practice, Home and Cards show
export const reviewSummarySchema = z.strictObject({
  due: z.int().nonnegative(),
  new: z.int().nonnegative(),
  total: z.int().nonnegative(),
  next_due_at: z.iso.datetime({ offset: true }).optional(),
})

export type ReviewSummaryRow = z.infer<typeof reviewSummarySchema>
