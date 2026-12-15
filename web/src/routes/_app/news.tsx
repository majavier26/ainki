import { IconNews } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { EmptyState } from '../../components/EmptyState'

export const Route = createFileRoute('/_app/news')({
  staticData: { title: 'News' },
  component: NewsPage,
})

function NewsPage() {
  const languageName = 'your language' // TODO(S0-03): useCurrentLanguage()
  return (
    <EmptyState
      icon={IconNews}
      title={`Read the news in ${languageName}`}
      body="Short articles every morning, glossed word by word."
      arrives="Sprint 3"
    />
  )
}
