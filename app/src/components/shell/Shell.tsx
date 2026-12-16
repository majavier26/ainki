import { AppShell } from '@mantine/core'
import { Outlet } from '@tanstack/react-router'
import { Header } from './Header'
import classes from './Shell.module.css'
import { TabBar } from './TabBar'
import { useIsFullScreen, usePageTitle } from './useShellMatches'

const HEADER_HEIGHT = 64
const TAB_BAR_HEIGHT = 74

export const Shell = () => {
  const fullScreen = useIsFullScreen()
  const title = usePageTitle()

  return (
    <AppShell
      header={{ height: HEADER_HEIGHT, collapsed: fullScreen }}
      footer={{ height: TAB_BAR_HEIGHT, collapsed: fullScreen }}
      classNames={{
        root: classes.root,
        header: classes.header,
        main: classes.main,
        footer: classes.footer,
      }}
    >
      {!fullScreen && (
        <AppShell.Header>
          <Header title={title} />
        </AppShell.Header>
      )}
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
