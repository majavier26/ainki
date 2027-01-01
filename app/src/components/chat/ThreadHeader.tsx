import { ActionIcon } from '@mantine/core'
import { IconChevronLeft } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import classes from './Chat.module.css'

type Props = { title: string; languageName: string }

export const ThreadHeader = ({ title, languageName }: Props) => (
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
    <div className={classes.heading}>
      <h1 className={classes.title}>{title}</h1>
      <span className={classes.kind}>Chat · {languageName}</span>
    </div>
  </header>
)
