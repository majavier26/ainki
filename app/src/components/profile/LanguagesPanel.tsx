import { useSuspenseQuery } from '@tanstack/react-query'
import { userLanguagesQuery } from '../../api/queries/languages'
import classes from './Profile.module.css'

export const LanguagesPanel = () => {
  const { data: languages } = useSuspenseQuery(userLanguagesQuery)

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
    </section>
  )
}
