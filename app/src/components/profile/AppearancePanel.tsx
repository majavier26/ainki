import { SegmentedControl, useMantineColorScheme, type MantineColorScheme } from '@mantine/core'
import classes from './Profile.module.css'

const CHOICES = [
  { value: 'auto', label: 'System', note: 'Follows your device’s setting.' },
  { value: 'light', label: 'Light', note: 'Always light, whatever your device uses.' },
  { value: 'dark', label: 'Dark', note: 'Always dark, whatever your device uses.' },
] as const satisfies readonly { value: MantineColorScheme; label: string; note: string }[]

const isChoice = (value: string): value is MantineColorScheme =>
  CHOICES.some((choice) => choice.value === value)

/**
 * System, Light or Dark. Applies at once on every screen and is remembered on this device (the
 * colour-scheme manager in colorScheme.ts); index.html reads it before the next load paints.
 */
export const AppearancePanel = () => {
  const { colorScheme, setColorScheme } = useMantineColorScheme()
  const note = CHOICES.find((choice) => choice.value === colorScheme)?.note

  return (
    <section className={classes.panel} aria-labelledby="appearance-heading">
      <h2 id="appearance-heading" className={classes.heading}>
        Appearance
      </h2>
      <SegmentedControl
        aria-labelledby="appearance-heading"
        data={CHOICES.map(({ value, label }) => ({ value, label }))}
        value={colorScheme}
        onChange={(value) => {
          if (isChoice(value)) setColorScheme(value)
        }}
        fullWidth
      />
      <p className={classes.note}>{note}</p>
    </section>
  )
}
