import { useMatches } from '@tanstack/react-router'
import { useIsDesktop } from '../../hooks/useIsDesktop'

/** True when a matched route takes the whole screen at the current size (`staticData.fullScreen`). */
export const useIsFullScreen = (): boolean => {
  const isDesktop = useIsDesktop()
  const mode = useMatches({
    select: (matches) =>
      matches.findLast((match) => match.staticData.fullScreen)?.staticData.fullScreen,
  })
  return mode === 'always' || (mode === 'phone' && !isDesktop)
}

/** The title of the deepest matched route that sets one. */
export const usePageTitle = (): string =>
  useMatches({
    select: (matches) =>
      matches.findLast((match) => match.staticData.title)?.staticData.title ?? '',
  })

/** True when any matched route draws a right column from 1024px. */
export const useHasAside = (): boolean =>
  useMatches({ select: (matches) => matches.some((match) => match.staticData.aside === true) })
