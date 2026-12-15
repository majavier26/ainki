import { MantineProvider } from '@mantine/core'
import {
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
  RouterProvider,
} from '@tanstack/react-router'
import { render } from '@testing-library/react'
import { Shell } from '../components/shell/Shell'
import { theme } from '../theme'

const PAGES = ['/', '/chats', '/practice', '/news', '/cards', '/profile'] as const

/** Renders the shell at `path` inside a memory-history router with stand-in pages. */
export const renderShellAt = (path: string) => {
  const rootRoute = createRootRoute({ component: Shell })
  const pages = PAGES.map((page) =>
    createRoute({
      getParentRoute: () => rootRoute,
      path: page,
      staticData: { title: `Title of ${page}` },
      component: () => <p>Page {page}</p>,
    }),
  )
  const fullScreen = createRoute({
    getParentRoute: () => rootRoute,
    path: '/full',
    staticData: { fullScreen: true },
    component: () => <p>Full-screen page</p>,
  })
  const router = createRouter({
    routeTree: rootRoute.addChildren([...pages, fullScreen]),
    history: createMemoryHistory({ initialEntries: [path] }),
  })

  return render(
    <MantineProvider theme={theme}>
      <RouterProvider router={router} />
    </MantineProvider>,
  )
}
