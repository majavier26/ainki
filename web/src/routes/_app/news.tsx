import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/_app/news')({
  staticData: { title: 'News' },
  component: NewsPage,
})

function NewsPage() {
  return null
}
