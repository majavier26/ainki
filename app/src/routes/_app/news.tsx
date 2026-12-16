import { IconNews } from '@tabler/icons-react'
import { createFileRoute } from '@tanstack/react-router'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { EmptyState } from '../../components/EmptyState'

export const Route = createFileRoute('/_app/news')({
  staticData: { title: 'News' },
  component: NewsPage,
})

function NewsPage() {
  const languageName = useCurrentLanguage().name
  return (
    <EmptyState
      icon={IconNews}
      title={`Read the news in ${languageName}`}
      body="Short articles every morning, glossed word by word."
      arrives="Sprint 3"
    />
  )
}
