import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const html = readFileSync(join(import.meta.dirname, '..', 'index.html'), 'utf8')
// Read as text: this folder's tsconfig is Node's, which can't import the app's modules
const source = readFileSync(join(import.meta.dirname, '..', 'src', 'colorScheme.ts'), 'utf8')
const COLOR_SCHEME_KEY = /COLOR_SCHEME_KEY = '([^']+)'/.exec(source)?.[1] ?? 'missing'
const script = /<script>([\s\S]*?)<\/script>/.exec(html)?.[1] ?? ''

type Painted = { scheme: string | undefined; colorScheme: string }

/** Runs index.html's inline script with a saved choice and a device preference */
const run = (saved: string | null, deviceDark: boolean): Painted => {
  const attributes = new Map<string, string>()
  const root = {
    setAttribute: (name: string, value: string) => attributes.set(name, value),
    style: { colorScheme: '' },
  }
  const fakeWindow = {
    localStorage: { getItem: (key: string) => (key === COLOR_SCHEME_KEY ? saved : null) },
    matchMedia: (query: string) => ({
      matches: query === '(prefers-color-scheme: dark)' && deviceDark,
    }),
  }
  new Function('window', 'document', script)(fakeWindow, { documentElement: root })
  return {
    scheme: attributes.get('data-mantine-color-scheme'),
    colorScheme: root.style.colorScheme,
  }
}

describe("index.html's colour scheme script", () => {
  it('reads the same key the app saves the choice under', () => {
    expect(script).toContain(`'${COLOR_SCHEME_KEY}'`)
  })

  it('uses a saved Light or Dark, whatever the device says', () => {
    expect(run('light', true)).toEqual({ scheme: 'light', colorScheme: 'light' })
    expect(run('dark', false)).toEqual({ scheme: 'dark', colorScheme: 'dark' })
  })

  it('follows the device when the choice is System or nothing is saved', () => {
    expect(run('auto', true).scheme).toBe('dark')
    expect(run(null, true).scheme).toBe('dark')
    expect(run(null, false).scheme).toBe('light')
    expect(run('nonsense', false).scheme).toBe('light')
  })
})
