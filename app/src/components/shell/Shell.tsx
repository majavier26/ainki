import { AppShell } from '@mantine/core'
import { Outlet } from '@tanstack/react-router'
import { useEffect } from 'react'
import { useIsDesktop } from '../../hooks/useIsDesktop'
import { DESKTOP } from '../../styles/breakpoints'
import { AddLanguageProvider } from '../languages/AddLanguageProvider'
import classes from './Shell.module.css'
import { Sidebar } from './Sidebar'
import { TabBar } from './TabBar'
import { useHasAside, useIsFullScreen, usePageTitle } from './useShellMatches'

const TAB_BAR_HEIGHT = 74
/** The sidebar card (186px) and the 13px of ground to its left */
const SIDEBAR_WIDTH = 199
/** The right column (240px) and the 13px of ground to its right */
const ASIDE_WIDTH = 253
const APP_NAME = 'Language app'

/**
 * The signed-in layout: the page, with the tab bar below 1024px and the sidebar from 1024px. The
 * page (the Outlet) sits in the same place at both sizes, so crossing 1024px keeps its state.
 * There's no shared header: Home and Profile draw theirs, and the info pages open with a hero.
 */
export const Shell = () => {
  const fullScreen = useIsFullScreen()
  const isDesktop = useIsDesktop()
  const hasAside = useHasAside()
  const title = usePageTitle()

  useEffect(() => {
    document.title = title ? `${title} · ${APP_NAME}` : APP_NAME
  }, [title])

  return (
    <AddLanguageProvider>
      <AppShell
        navbar={{
          width: SIDEBAR_WIDTH,
          breakpoint: DESKTOP,
          collapsed: { mobile: true, desktop: fullScreen },
        }}
        aside={{
          width: ASIDE_WIDTH,
          breakpoint: DESKTOP,
          collapsed: { mobile: true, desktop: fullScreen || !hasAside },
        }}
        footer={{ height: TAB_BAR_HEIGHT, collapsed: fullScreen || isDesktop }}
        classNames={{
          root: classes.root,
          navbar: classes.navbar,
          main: classes.main,
          footer: classes.footer,
        }}
      >
        {isDesktop && !fullScreen && (
          <AppShell.Navbar>
            <Sidebar />
          </AppShell.Navbar>
        )}
        <AppShell.Main data-full-screen={fullScreen || undefined}>
          <div className={classes.panel} data-full-screen={fullScreen || undefined}>
            <Outlet />
          </div>
        </AppShell.Main>
        {!isDesktop && !fullScreen && (
          <AppShell.Footer>
            <TabBar />
          </AppShell.Footer>
        )}
      </AppShell>
    </AddLanguageProvider>
  )
}
