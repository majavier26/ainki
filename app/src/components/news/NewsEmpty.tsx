import { IconNews } from '@tabler/icons-react'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { ComingSoon } from '../info/ComingSoon'
import { InfoPage } from '../info/InfoPage'

/** News until Sprint 4 builds it: the hero, with nothing to start yet. */
export const NewsEmpty = () => {
  const { name } = useCurrentLanguage()
  return (
    <InfoPage
      title="Read today’s news"
      line={`${name} · no stories yet`}
      tone="news"
      icon={IconNews}
    >
      <ComingSoon body="Short articles every morning, glossed word by word." arrives="Sprint 4" />
    </InfoPage>
  )
}
