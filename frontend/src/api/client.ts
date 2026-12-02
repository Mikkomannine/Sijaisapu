// Minimal JSON fetch helper for the backend API.

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message?: string) {
    super(message ?? `API request failed with status ${status}`)
    this.name = 'ApiError'
    this.status = status
  }
}

// Fetches `path` and parses the JSON body. Non-2xx responses throw ApiError;
// network failures propagate as the fetch TypeError.
export async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path, { headers: { Accept: 'application/json' } })
  if (!response.ok) {
    throw new ApiError(response.status)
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
    throw new ApiError(response.status)
  }
  return (await response.json()) as T
}
