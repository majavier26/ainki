import '@tanstack/react-router'

declare module '@tanstack/react-router' {
  interface StaticDataRouteOption {
    /** The route takes the whole screen and brings its own header, so the layout hides its header
     and tab bar (the chat thread) */
    fullScreen?: boolean
    /** The page title the header shows */
    title?: string
  }
}
