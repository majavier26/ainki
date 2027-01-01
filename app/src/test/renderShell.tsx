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
import { Suspense, type ComponentType } from 'react'
import { toMe } from '../api/adapters/me'
import { keys } from '../api/keys'
import { Shell } from '../components/shell/Shell'
import type { Me } from '../domain/user'
import { colorSchemeManager } from '../colorScheme'
import { theme } from '../theme'
import { meRow } from './fixtures'

const PAGES = ['/', '/chats', '/practice', '/news', '/cards', '/profile'] as const
type Page = (typeof PAGES)[number]
/** Pages that are full screen in the app too, so the shell treats them the same here */
const FULL_SCREEN: readonly Page[] = ['/practice']

/** Real page components to mount in place of the stand-ins, such as Home */
export type PageOverrides = Partial<Record<Page, ComponentType>>

export const testQueryClient = (me: Me = toMe(meRow())): QueryClient => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: Infinity } },
  })
  queryClient.setQueryData(keys.me(), me)
  return queryClient
}

/**
 * Renders the shell at `path`, signed in, inside a memory-history router with stand-in pages.
 * `pages` swaps a stand-in for the real page; it renders inside Suspense, as the app's does.
 */
export const renderShellAt = (
  path: string,
  queryClient: QueryClient = testQueryClient(),
  pages: PageOverrides = {},
) => {
  const rootRoute = createRootRoute({ component: Shell })
  const pageRoutes = PAGES.map((page) => {
    const Real = pages[page]
    return createRoute({
      getParentRoute: () => rootRoute,
      path: page,
      staticData: { title: `Title of ${page}`, fullScreen: FULL_SCREEN.includes(page) },
      component: Real
        ? () => (
            <Suspense fallback={<p>Loading</p>}>
              <Real />
            </Suspense>
          )
        : () => <p>Page {page}</p>,
    })
  })
  const fullScreen = createRoute({
    getParentRoute: () => rootRoute,
    path: '/full',
    staticData: { fullScreen: true },
    component: () => <p>Full-screen page</p>,
  })
  const router = createRouter({
    routeTree: rootRoute.addChildren([...pageRoutes, fullScreen]),
    history: createMemoryHistory({ initialEntries: [path] }),
  })

  const view = render(
    <MantineProvider
      theme={theme}
      env="test"
      defaultColorScheme="auto"
      colorSchemeManager={colorSchemeManager}
    >
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </MantineProvider>,
  )
  return { ...view, router }
}
