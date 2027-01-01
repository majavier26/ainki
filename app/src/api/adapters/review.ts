import type { ReviewSummary } from '../../domain/review'
import type { ReviewSummaryRow } from '../schemas/review'

export const toReviewSummary = (row: ReviewSummaryRow): ReviewSummary => ({
  due: row.due,
  new: row.new,
  total: row.total,
  nextDueAt: row.next_due_at ? new Date(row.next_due_at) : null,
})
