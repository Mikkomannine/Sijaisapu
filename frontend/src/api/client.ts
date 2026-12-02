// Minimal JSON fetch helper for the backend API.

export class ApiError extends Error {
  readonly status: number
  // Business rule error fields (decision P-024). `detail` is a Finnish message shown as is.
  readonly code?: string
  readonly detail?: string

  constructor(status: number, body?: { code?: string; detail?: string }) {
    super(body?.detail ?? `API request failed with status ${status}`)
    this.name = 'ApiError'
    this.status = status
    this.code = body?.code
    this.detail = body?.detail
  }
}

// Reads `code` and `detail` from an error body when they are strings. FastAPI's own
// validation errors have a list as `detail`, so it is left out.
async function toApiError(response: Response): Promise<ApiError> {
  let body: unknown
  try {
    body = await response.json()
  } catch {
    return new ApiError(response.status)
  }
  if (typeof body !== 'object' || body === null) {
    return new ApiError(response.status)
  }
  const { code, detail } = body as Record<string, unknown>
  return new ApiError(response.status, {
    code: typeof code === 'string' ? code : undefined,
    detail: typeof detail === 'string' ? detail : undefined,
  })
}

// Fetches `path` and parses the JSON body. Non-2xx responses throw ApiError;
// network failures propagate as the fetch TypeError.
export async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path, { headers: { Accept: 'application/json' } })
  if (!response.ok) {
    throw await toApiError(response)
  }
  return (await response.json()) as T
}

// Posts `body` as JSON (or no body) to `path` and parses the JSON response.
// Errors behave like getJson: non-2xx throws ApiError, network failures propagate.
export async function postJson<T>(path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  const init: RequestInit = { method: 'POST', headers }
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }
  const response = await fetch(path, init)
  if (!response.ok) {
    throw await toApiError(response)
  }
  return (await response.json()) as T
}
