import { Center, Loader, Menu, Modal, UnstyledButton } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { IconCheck, IconChevronDown, IconPlus } from '@tabler/icons-react'
import { useQuery } from '@tanstack/react-query'
import { Suspense, useState } from 'react'
import { useCurrentLanguage, useMakeCurrent } from '../../api/queries/currentLanguage'
import { userLanguagesQuery } from '../../api/queries/languages'
import { LanguageLevelForm } from '../languages/LanguageLevelForm'
import classes from './Header.module.css'

export const LanguageSwitcher = () => {
  const current = useCurrentLanguage()
  const [menuOpen, setMenuOpen] = useState(false)
  const [addOpen, addModal] = useDisclosure(false)
  // Fetched when the menu opens, not on every page
  const userLanguages = useQuery({ ...userLanguagesQuery, enabled: menuOpen || addOpen })
  const makeCurrent = useMakeCurrent()

  return (
    <>
      <Menu opened={menuOpen} onChange={setMenuOpen} position="bottom-start" width={240}>
        <Menu.Target>
          <UnstyledButton
            className={classes.switcher}
            aria-label={`Studying ${current.name}. Switch language`}
          >
            <span className={classes.code}>{current.code.toUpperCase()}</span>
            <span className={classes.languageName}>{current.name}</span>
            <IconChevronDown size={16} aria-hidden />
          </UnstyledButton>
        </Menu.Target>
        <Menu.Dropdown>
          <Menu.Label>Your languages</Menu.Label>
          {userLanguages.isPending && (
            <Center py="xs">
              <Loader size="sm" />
            </Center>
          )}
          {userLanguages.data?.map((language) => (
            <Menu.Item
              key={language.id}
              onClick={() => {
                if (!language.isCurrent) makeCurrent.mutate(language.id)
              }}
              rightSection={language.isCurrent ? <IconCheck size={16} aria-hidden /> : null}
              aria-current={language.isCurrent ? 'true' : undefined}
            >
              {language.name} · {language.level}
            </Menu.Item>
          ))}
          <Menu.Divider />
          <Menu.Item leftSection={<IconPlus size={16} aria-hidden />} onClick={addModal.open}>
            Add a language
          </Menu.Item>
        </Menu.Dropdown>
      </Menu>

      <Modal opened={addOpen} onClose={addModal.close} title="Add a language" centered>
        <Suspense
          fallback={
            <Center py="lg">
              <Loader />
            </Center>
          }
        >
          <LanguageLevelForm
            takenCodes={userLanguages.data?.map((language): string => language.code) ?? []}
            submitLabel="Add language"
            onAdded={addModal.close}
          />
        </Suspense>
      </Modal>
    </>
  )
}
