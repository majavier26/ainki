import { describe, expect, it } from 'vitest'
import { safeRedirect, where } from './routing'
import type { Me } from './user'

const me: Me = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'ian@example.com',
  displayName: 'Ian',
  timezone: 'Asia/Manila',
  glossLanguage: 'en',
  currentLanguage: null,
}

describe('where', () => {
  it('sends a signed-out visitor to /sign-in', () => {
    expect(where(null)).toBe('/sign-in')
  })

  it('sends someone with no language to /welcome', () => {
    expect(where(me)).toBe('/welcome')
  })

  it('lets someone with a current language stay', () => {
    const learning: Me = {
      ...me,
      currentLanguage: {
        id: '00000000-0000-4000-8000-000000000002',
        code: 'es',
        name: 'Spanish',
        level: 'A2',
        glossView: 'meaning',
        targetRetention: 0.9,
      },
    }
    expect(where(learning)).toBeNull()
  })
})

describe('safeRedirect', () => {
  it('keeps a path inside the app', () => {
    expect(safeRedirect('/chats?x=1')).toBe('/chats?x=1')
  })

  it.each([undefined, 'https://evil.example', '//evil.example', '/\\evil.example', 'chats'])(
    'falls back to / for %s',
    (target) => {
      expect(safeRedirect(target)).toBe('/')
    },
  )
})
