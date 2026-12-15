import '@tanstack/react-router'

declare module '@tanstack/react-router' {
  interface StaticDataRouteOption {
    /** The route takes the whole screen, so the layout hides the tab bar (Sprint 1's chat thread) */
    fullScreen?: boolean
    /** The page title the header shows */
    title?: string
  }
}
