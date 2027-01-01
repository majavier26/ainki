import '@tanstack/react-router'

declare module '@tanstack/react-router' {
  interface StaticDataRouteOption {
    /**
     * The route takes the whole screen: no tab bar, no sidebar, no panel card. 'always' at both
     * sizes (practice); 'phone' below 1024px only, keeping the sidebar from 1024px (the chat)
     */
    fullScreen?: 'always' | 'phone'
    /** The page title, shown in the browser tab */
    title?: string
    /** The route draws a right column from 1024px (RightColumn), so the layout keeps room for it */
    aside?: boolean
  }
}
