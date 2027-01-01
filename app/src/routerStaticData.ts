import '@tanstack/react-router'

declare module '@tanstack/react-router' {
  interface StaticDataRouteOption {
    /** The route takes the whole screen, so the layout hides the tab bar (Sprint 1's chat thread) */
    fullScreen?: boolean
    /** The page title, shown in the browser tab */
    title?: string
    /** The route draws a right column from 1024px (RightColumn), so the layout keeps room for it */
    aside?: boolean
  }
}
