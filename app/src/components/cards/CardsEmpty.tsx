import { IconCards } from '@tabler/icons-react'
import { useCurrentLanguage } from '../../api/queries/currentLanguage'
import { ComingSoon } from '../info/ComingSoon'
import { InfoPage } from '../info/InfoPage'

/** Cards until Sprint 1 saves words: the hero, with nothing due. */
export const CardsEmpty = () => {
  const { name } = useCurrentLanguage()
  return (
    <InfoPage
      title="Review your cards"
      line={`${name} · nothing due right now`}
      tone="practice"
      icon={IconCards}
      start={{ kind: 'button', label: 'Start', onClick: () => {}, disabled: true }}
    >
      <ComingSoon body="Every word you save, with where it came from." arrives="Sprint 1" />
    </InfoPage>
  )
}
