import { useMatches } from '@tanstack/react-router'

/** True when any matched route sets `staticData.fullScreen`. */
export const useIsFullScreen = (): boolean =>
  useMatches({ select: (matches) => matches.some((match) => match.staticData.fullScreen === true) })

/** The title of the deepest matched route that sets one. */
export const usePageTitle = (): string =>
  useMatches({
    select: (matches) =>
      matches.findLast((match) => match.staticData.title)?.staticData.title ?? '',
  })

/** True when any matched route draws a right column from 1024px. */
export const useHasAside = (): boolean =>
  useMatches({ select: (matches) => matches.some((match) => match.staticData.aside === true) })
