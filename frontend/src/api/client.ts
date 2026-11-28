// Small fetch wrapper. Every backend error follows the ApiError shape from the HLD.

export type ApiErrorBody = {
  code: string
  message: string
  timestamp: string
  path: string
}

export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, body: ApiErrorBody) {
    super(body.message)
    this.status = status
    this.code = body.code
  }
}

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

export async function apiFetch<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`${BASE_URL}${path}`, { ...init, headers })

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as ApiErrorBody | null
    throw new ApiError(response.status, body ?? {
      code: 'UNKNOWN',
      message: `Request failed with status ${response.status}`,
      timestamp: new Date().toISOString(),
      path,
    })
  }

  return (await response.json()) as T
}

export type Ping = { status: string; time: string }

export const getPing = () => apiFetch<Ping>('/ping')
