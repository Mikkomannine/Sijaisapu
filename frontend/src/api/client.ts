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
