import { createTheme, type MantineColorsTuple } from '@mantine/core'

const lav: MantineColorsTuple = [
  '#f0eeff',
  '#dedaff',
  '#bcb3ff',
  '#9a8bfa',
  '#7d6cf2',
  '#6c5ce7',
  '#5b4bd6',
  '#4a3bc4',
  '#3c2f9f',
  '#2a1f80',
]

const fontFamily = "'Plus Jakarta Sans Variable', 'Noto Sans JP', system-ui, sans-serif"

export const theme = createTheme({
  fontFamily,
  headings: { fontFamily },
  colors: { lav },
  primaryColor: 'lav',
  primaryShade: { light: 5, dark: 4 },
  defaultRadius: 'md',
})
