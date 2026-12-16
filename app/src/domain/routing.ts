import type { Me } from './user'

/** Where a visitor must go before they can use the app, or null when they can stay. */
export const where = (me: Me | null): '/sign-in' | '/welcome' | null => {
  if (me === null) return '/sign-in'
  if (me.currentLanguage === null) return '/welcome'
  return null
}

/** A redirect target that stays inside the app, so a crafted link can't send you elsewhere. */
export const safeRedirect = (target: string | undefined): string =>
  target !== undefined && target.startsWith('/') && !/^\/[/\\]/.test(target) ? target : '/'
