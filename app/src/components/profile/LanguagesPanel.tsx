import { Button } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { IconPlus } from '@tabler/icons-react'
import { useSuspenseQuery } from '@tanstack/react-query'
import { userLanguagesQuery } from '../../api/queries/languages'
import { AddLanguageDialog } from '../languages/AddLanguageDialog'
import classes from './Profile.module.css'

export const LanguagesPanel = () => {
  const { data: languages } = useSuspenseQuery(userLanguagesQuery)
  const [addOpen, addDialog] = useDisclosure(false)

  return (
    <section className={classes.panel} aria-labelledby="languages-heading">
      <h2 id="languages-heading" className={classes.heading}>
        Your languages
      </h2>
      <ul className={classes.list}>
        {languages.map((language) => (
          <li key={language.id} className={classes.row}>
            <span>
              {language.name}
              {language.isCurrent && <span className={classes.current}> · current</span>}
            </span>
            <span className={classes.level}>{language.level}</span>
          </li>
        ))}
      </ul>
      <Button
        variant="light"
        leftSection={<IconPlus size={16} aria-hidden />}
        onClick={addDialog.open}
        mt="sm"
        fullWidth
      >
        Add any language
      </Button>
      <AddLanguageDialog
        opened={addOpen}
        onClose={addDialog.close}
        takenCodes={languages.map((language): string => language.code)}
      />
    </section>
  )
}
