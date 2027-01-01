import { readdirSync, readFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { describe, expect, it } from 'vitest'

// Every stylesheet in the app, as written. This test reads files, so it lives outside src/ with
// Node's types (tsconfig.node.json)
const SRC = join(import.meta.dirname, '..', 'src')
const sheets: [string, string][] = readdirSync(SRC, { recursive: true, encoding: 'utf8' })
  .filter((file: string) => file.endsWith('.css'))
  .map((file): [string, string] => [
    relative(SRC, join(SRC, file)),
    readFileSync(join(SRC, file), 'utf8'),
  ])

/** Each px font size a sheet sets, directly or through a font-size token */
const fontSizes = (css: string): number[] =>
  [
    ...css.matchAll(/(?:font-size|--fs-[\w-]+|--mantine-font-size-\w+)\s*:\s*(\d+(?:\.\d+)?)px/g),
  ].map((match): number => Number(match[1]))

describe('the type scale', () => {
  it('reads every stylesheet', () => {
    expect(sheets.length).toBeGreaterThan(10)
  })

  it.each(sheets)('%s has no text under 12px', (_, css) => {
    expect(fontSizes(css).filter((px) => px < 12)).toEqual([])
  })

  // The desktop sizes are real sizes, not a shrunk phone. (transform: scale() stays allowed for
  // animating one element, like the round button popping in.)
  it('never sizes the page with zoom', () => {
    for (const [, css] of sheets) {
      expect(css).not.toMatch(/\bzoom\s*:/)
    }
  })
})

// Every colour comes from the palette in styles/tokens.css, which has a light and a dark value,
// so no component can stay light in dark mode
const TOKENS = join('styles', 'tokens.css')
const FIXED_COLOUR = /#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?|light-dark)\(/i

const components: [string, string][] = readdirSync(SRC, { recursive: true, encoding: 'utf8' })
  .filter((file: string) => file.endsWith('.tsx'))
  .map((file): [string, string] => [file, readFileSync(join(SRC, file), 'utf8')])

describe('colours', () => {
  it.each(sheets.filter(([file]) => file !== TOKENS))('%s uses only palette tokens', (_, css) => {
    expect(css).not.toMatch(FIXED_COLOUR)
  })

  it.each(components)('%s sets no fixed colour', (_, source) => {
    expect(source).not.toMatch(FIXED_COLOUR)
  })
})
