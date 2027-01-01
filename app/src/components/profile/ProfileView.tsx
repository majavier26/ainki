import { HomeHeader } from '../shell/HomeHeader'
import { AccountPanel } from './AccountPanel'
import { AppearancePanel } from './AppearancePanel'
import { LanguagesPanel } from './LanguagesPanel'
import classes from './Profile.module.css'
import { SignOutButton } from './SignOutButton'

export const ProfileView = () => (
  <div className={classes.view}>
    <HomeHeader />
    <AccountPanel />
    <LanguagesPanel />
    <AppearancePanel />
    <SignOutButton />
  </div>
)
