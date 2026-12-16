import { MantineProvider } from '@mantine/core'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
  RouterProvider,
} from '@tanstack/react-router'
import { render } from '@testing-library/react'
import { toMe } from '../api/adapters/me'
import { keys } from '../api/keys'
import { Shell } from '../components/shell/Shell'
import type { Me } from '../domain/user'
import { theme } from '../theme'
import { meRow } from './fixtures'

const PAGES = ['/', '/chats', '/practice', '/news', '/cards', '/profile'] as const

export const testQueryClient = (me: Me = toMe(meRow())): QueryClient => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  })
  queryClient.setQueryData(keys.me(), me)
  return queryClient
}

/** Renders the shell at `path`, signed in, inside a memory-history router with stand-in pages. */
export const renderShellAt = (path: string, queryClient: QueryClient = testQueryClient()) => {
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
    <MantineProvider theme={theme} env="test">
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </MantineProvider>,
  )
}
