import { createFileRoute } from '@tanstack/react-router'
import { NewsEmpty } from '../../components/news/NewsEmpty'

export const Route = createFileRoute('/_app/news')({
  staticData: { title: 'News' },
  component: NewsPage,
})

function NewsPage() {
  return <NewsEmpty />
}
