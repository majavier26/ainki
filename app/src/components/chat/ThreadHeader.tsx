import { ActionIcon, SegmentedControl } from '@mantine/core'
import { IconChevronLeft } from '@tabler/icons-react'
import { Link } from '@tanstack/react-router'
import type { GlossView } from '../../domain/user'
import classes from './Chat.module.css'

type Props = {
  title: string
  languageName: string
  glossView: GlossView
  onGlossView: (view: GlossView) => void
}

const VIEWS = [
  { value: 'meaning', label: 'Meaning' },
  { value: 'word_by_word', label: 'Word by word' },
]

export const ThreadHeader = ({ title, languageName, glossView, onGlossView }: Props) => (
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
    <SegmentedControl
      className={classes.viewSwitch}
      size="xs"
      radius="xl"
      aria-label="How replies are glossed"
      data={VIEWS}
      value={glossView}
      onChange={(value) => onGlossView(value === 'word_by_word' ? 'word_by_word' : 'meaning')}
    />
  </header>
)
