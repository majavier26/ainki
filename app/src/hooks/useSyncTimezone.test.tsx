import { QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch } from '../api/http'
import { meRow } from '../test/fixtures'
import { testQueryClient } from '../test/renderShell'
import { useSyncTimezone } from './useSyncTimezone'

vi.mock('../api/http', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../api/http')>()),
  apiFetch: vi.fn(),
}))

const mockDeviceTimezone = (timeZone: string) => {
  const real = Intl.DateTimeFormat.prototype.resolvedOptions
  vi.spyOn(Intl.DateTimeFormat.prototype, 'resolvedOptions').mockImplementation(function (
    this: Intl.DateTimeFormat,
  ) {
    return { ...real.call(this), timeZone }
  })
}

const renderSync = () => {
  const queryClient = testQueryClient() // me.timezone is Asia/Manila
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
  return renderHook(() => useSyncTimezone(), { wrapper })
}

describe('useSyncTimezone', () => {
  beforeEach(() => {
    vi.mocked(apiFetch).mockReset()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('sends one PATCH when the device zone differs from me.timezone', async () => {
    mockDeviceTimezone('Europe/Madrid')
    vi.mocked(apiFetch).mockImplementation(async (_path: string, schema: z.ZodType) =>
      schema.parse({ ...meRow(), timezone: 'Europe/Madrid' }),
    )

    const { rerender } = renderSync()
    rerender()

    await waitFor(() => {
      expect(apiFetch).toHaveBeenCalledTimes(1)
    })
    expect(apiFetch).toHaveBeenCalledWith('/api/me', expect.anything(), {
      method: 'PATCH',
      json: { timezone: 'Europe/Madrid', display_name: undefined },
    })
  })

  it('sends nothing when the zones match', () => {
    mockDeviceTimezone('Asia/Manila')

    renderSync()

    expect(apiFetch).not.toHaveBeenCalled()
  })

  it('does not loop when the PATCH fails', async () => {
    mockDeviceTimezone('Europe/Madrid')
    vi.mocked(apiFetch).mockRejectedValue(new Error('offline'))

    const { rerender } = renderSync()
    await waitFor(() => {
      expect(apiFetch).toHaveBeenCalledTimes(1)
    })
    rerender()
    rerender()

    expect(apiFetch).toHaveBeenCalledTimes(1)
  })
})
