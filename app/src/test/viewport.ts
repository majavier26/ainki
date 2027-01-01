import { vi } from 'vitest'
import { DESKTOP_QUERY } from '../styles/breakpoints'

type Listener = (event: { matches: boolean; media: string }) => void

let size: 'phone' | 'desktop' = 'phone'
/** Everyone listening to a media query, so a resize can tell them, as a browser does */
const listeners = new Map<string, Set<Listener>>()

const matches = (query: string): boolean => size === 'desktop' && query === DESKTOP_QUERY

const mediaQueryList = (query: string) => {
  const forQuery = listeners.get(query) ?? new Set<Listener>()
  listeners.set(query, forQuery)
  return {
    get matches() {
      return matches(query)
    },
    media: query,
    onchange: null,
    addListener: (listener: Listener) => forQuery.add(listener),
    removeListener: (listener: Listener) => forQuery.delete(listener),
    addEventListener: (_: string, listener: Listener) => forQuery.add(listener),
    removeEventListener: (_: string, listener: Listener) => forQuery.delete(listener),
    dispatchEvent: vi.fn(),
  }
}

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  configurable: true,
  value: mediaQueryList,
})

/**
 * Pretends the window is phone-sized or desktop-sized, and tells every media query listener, as
 * a browser does on resize. jsdom has no layout, so only matchMedia changes: the desktop query
 * matches, every other query doesn't. Wrap a mid-test change in act().
 */
export const setViewport = (next: 'phone' | 'desktop'): void => {
  size = next
  for (const [query, forQuery] of listeners) {
    for (const listener of forQuery) listener({ matches: matches(query), media: query })
  }
}

/** Back to phone-sized with no listeners, between tests */
export const resetViewport = (): void => {
  size = 'phone'
  listeners.clear()
}
