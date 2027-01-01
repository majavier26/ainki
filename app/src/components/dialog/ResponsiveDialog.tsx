import { Modal } from '@mantine/core'
import type { ReactNode } from 'react'
import { useIsDesktop } from '../../hooks/useIsDesktop'
import classes from './ResponsiveDialog.module.css'

type Props = {
  opened: boolean
  onClose: () => void
  title: string
  children: ReactNode
}

/**
 * Every dialog goes through this: a bottom sheet below 1024px, a centred dialog from 1024px. It's
 * one Modal styled by CSS, never a Modal swapped for a Drawer, so resizing across 1024px keeps
 * the dialog open with what's typed in it. Only the open animation follows the size.
 */
export const ResponsiveDialog = ({ opened, onClose, title, children }: Props) => {
  const isDesktop = useIsDesktop()
  return (
    <Modal
      opened={opened}
      onClose={onClose}
      title={title}
      centered
      transitionProps={{ transition: isDesktop ? 'pop' : 'slide-up' }}
      classNames={{
        root: classes.root,
        inner: classes.inner,
        content: classes.content,
        header: classes.header,
        title: classes.title,
      }}
    >
      {children}
    </Modal>
  )
}

/** A dialog's buttons: stacked with the main one on top on the phone, on the right on desktop */
export const DialogActions = ({ children }: { children: ReactNode }) => (
  <div className={classes.actions}>{children}</div>
)
