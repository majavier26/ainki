import { AppShell } from '@mantine/core'
import { Outlet } from '@tanstack/react-router'
import { useEffect } from 'react'
import classes from './Shell.module.css'
import { TabBar } from './TabBar'
import { useIsFullScreen, usePageTitle } from './useShellMatches'

const TAB_BAR_HEIGHT = 74
const APP_NAME = 'Language app'

/**
 * The signed-in layout: the page and the tab bar. There's no shared header: Home and Profile draw
 * the language switcher and streak pill themselves, and the info pages open with their hero.
 */
export const Shell = () => {
  const fullScreen = useIsFullScreen()
  const title = usePageTitle()

  useEffect(() => {
    document.title = title ? `${title} · ${APP_NAME}` : APP_NAME
  }, [title])

  return (
    <AppShell
      footer={{ height: TAB_BAR_HEIGHT, collapsed: fullScreen }}
      classNames={{ root: classes.root, main: classes.main, footer: classes.footer }}
    >
      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
      {!fullScreen && (
        <AppShell.Footer>
          <TabBar />
        </AppShell.Footer>
      )}
    </AppShell>
  )
}
