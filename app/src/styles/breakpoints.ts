import breakpoints from './breakpoints.json'

/** Where the desktop layout starts: 64em, 1024px. CSS modules use the same value as $desktop. */
export const DESKTOP = breakpoints.desktop

/** The media query for the desktop layout */
export const DESKTOP_QUERY = `(min-width: ${DESKTOP})`
