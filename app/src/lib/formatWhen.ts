const startOfDay = (date: Date): Date =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate())

const DAY_MS = 24 * 60 * 60 * 1000

/**
 * When a chat was last active, for its row: the time if it was today, the weekday if it was in
 * the last six days, otherwise the date. Days are the device's local days.
 */
export const formatWhen = (when: Date, now: Date = new Date(), locale?: string): string => {
  const daysAgo = Math.round((startOfDay(now).getTime() - startOfDay(when).getTime()) / DAY_MS)
  if (daysAgo <= 0) {
    return when.toLocaleTimeString(locale, { hour: 'numeric', minute: '2-digit' })
  }
  if (daysAgo < 7) return when.toLocaleDateString(locale, { weekday: 'short' })
  return when.toLocaleDateString(locale, {
    day: 'numeric',
    month: 'short',
    ...(when.getFullYear() === now.getFullYear() ? {} : { year: 'numeric' }),
  })
}
