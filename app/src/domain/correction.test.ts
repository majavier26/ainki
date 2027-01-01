import { describe, expect, it } from 'vitest'
import { markRanges } from './correction'

describe('markRanges', () => {
  it('marks each range and keeps the text between', () => {
    expect(markRanges('Quiero visitar Kioto.', [{ start: 7, end: 14 }])).toEqual([
      { kind: 'plain', text: 'Quiero ' },
      { kind: 'marked', text: 'visitar' },
      { kind: 'plain', text: ' Kioto.' },
    ])
  })

  it('gives a gap for an empty range only when asked', () => {
    expect(markRanges('ab', [{ start: 1, end: 1 }])).toEqual([{ kind: 'plain', text: 'ab' }])
    expect(markRanges('ab', [{ start: 1, end: 1 }], true)).toEqual([
      { kind: 'plain', text: 'a' },
      { kind: 'gap' },
      { kind: 'plain', text: 'b' },
    ])
  })

  it('cuts by UTF-16 units, like the server', () => {
    // 😀 is two UTF-16 units
    expect(markRanges('😀 go', [{ start: 3, end: 5 }])).toEqual([
      { kind: 'plain', text: '😀 ' },
      { kind: 'marked', text: 'go' },
    ])
  })
})
