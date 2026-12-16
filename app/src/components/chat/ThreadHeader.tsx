import { ActionIcon } from '@mantine/core'
import { IconChevronLeft } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import classes from './Chat.module.css'

type Props = { title: string }

export const ThreadHeader = ({ title }: Props) => (
  <header className={classes.header}>
    <ActionIcon
      component={Link}
      to="/chats"
      variant="subtle"
      size={44}
      radius="xl"
      aria-label="Back to chats"
    >
      <IconChevronLeft size={24} />
    </ActionIcon>
    <h1 className={classes.title}>{title}</h1>
  </header>
)
