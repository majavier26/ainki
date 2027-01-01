import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { z } from 'zod'
import { apiFetch } from '../../api/http'
import { meRow, TURKISH_ID, userLanguageRows } from '../../test/fixtures'
import { renderShellAt } from '../../test/renderShell'
import { HomeView } from '../home/HomeView'

vi.mock('../../api/http', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../api/http')>()),
  apiFetch: vi.fn(),
}))

const responses: Record<string, unknown> = {
  '/api/user-languages': userLanguageRows,
  [`/api/user-languages/${TURKISH_ID}/make-current`]: meRow('tr'),
}

describe('LanguageSwitcher', () => {
  beforeEach(() => {
    vi.mocked(apiFetch).mockReset()
    vi.mocked(apiFetch).mockImplementation(async (path: string, schema: z.ZodType) =>
      schema.parse(responses[path]),
    )
  })

  it('shows the current language, and switching calls make-current and updates the header', async () => {
    renderShellAt('/', undefined, { '/': HomeView })

    const switcher = await screen.findByRole('button', { name: /Studying Spanish/ })
    expect(within(switcher).getByText('ES')).toBeInTheDocument()

    fireEvent.click(switcher)
    fireEvent.click(await screen.findByRole('menuitem', { name: /Turkish · A1/ }))

    await waitFor(() => {
      expect(apiFetch).toHaveBeenCalledWith(
        `/api/user-languages/${TURKISH_ID}/make-current`,
        expect.anything(),
        { method: 'POST' },
      )
    })
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Studying Turkish/ })).toBeInTheDocument()
    })
  })

  it('lists my languages with their levels', async () => {
    renderShellAt('/', undefined, { '/': HomeView })

    fireEvent.click(await screen.findByRole('button', { name: /Studying Spanish/ }))

    expect(await screen.findByRole('menuitem', { name: /Spanish · A2/ })).toBeInTheDocument()
    expect(screen.getByRole('menuitem', { name: /Add a language/ })).toBeInTheDocument()
  })
})
