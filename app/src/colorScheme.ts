import { localStorageColorSchemeManager } from '@mantine/core'

/**
 * Where the Appearance choice (auto, light or dark) is kept on this device. index.html's inline
 * script reads the same key before the app loads, so the two must match; a test checks that.
 */
export const COLOR_SCHEME_KEY = 'mantine-color-scheme-value'

export const colorSchemeManager = localStorageColorSchemeManager({ key: COLOR_SCHEME_KEY })
