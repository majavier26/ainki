import { z } from 'zod'

/** A failed API call. `status` tells a 401 from a 409. */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type ApiInit = {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  /** Sent as the JSON body */
  json?: unknown
  signal?: AbortSignal
}

const errorBodySchema = z.object({ detail: z.unknown() })

const errorMessage = async (res: Response): Promise<string> => {
  const parsed = errorBodySchema.safeParse(await res.json().catch((): unknown => null))
  const detail = parsed.success ? parsed.data.detail : null
  return typeof detail === 'string' ? detail : `Request failed with ${res.status}`
}

/**
 * Calls the API and parses the response with `schema`. Writes always send
 * `Content-Type: application/json`: the API refuses any other write (415). A 204 parses as
 * `undefined`.
 */
export const apiFetch = async <S extends z.ZodType>(
  path: `/api/${string}`,
  schema: S,
  init: ApiInit = {},
): Promise<z.infer<S>> => {
  const res = await fetch(path, {
    method: init.method ?? 'GET',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: init.json === undefined ? undefined : JSON.stringify(init.json),
    credentials: 'same-origin',
    signal: init.signal,
  })
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res))
  const data: unknown = res.status === 204 ? undefined : await res.json()
  return schema.parse(data)
}
