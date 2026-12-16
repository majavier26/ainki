import { describe, expect, it } from 'vitest'
import { healthSchema } from './health'

describe('healthSchema', () => {
  it('accepts {status: "ok", db: "ok"}', () => {
    expect(healthSchema.safeParse({ status: 'ok', db: 'ok' }).success).toBe(true)
  })

  it('rejects {status: 1}', () => {
    expect(healthSchema.safeParse({ status: 1, db: 'ok' }).success).toBe(false)
  })

  it('rejects a response without the database', () => {
    expect(healthSchema.safeParse({ status: 'ok' }).success).toBe(false)
  })
})
