import { describe, expect, it } from 'vitest'
import { healthSchema } from './health'

describe('healthSchema', () => {
  it('accepts {status: "ok"}', () => {
    expect(healthSchema.safeParse({ status: 'ok' }).success).toBe(true)
  })

  it('rejects {status: 1}', () => {
    expect(healthSchema.safeParse({ status: 1 }).success).toBe(false)
  })
})
