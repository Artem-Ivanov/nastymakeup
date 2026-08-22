export interface User {
  id: string
  email: string
}

export type ApiErrorCode =
  | 'INVALID_CREDENTIALS'
  | 'UNAUTHORIZED'
  | 'DATABASE_UNAVAILABLE'
  | 'SERVICE_UNAVAILABLE'
  | 'RATE_LIMITED'
  | 'VALIDATION_ERROR'
  | 'UNKNOWN'

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: ApiErrorCode,
  ) {
    super(code)
    this.name = 'ApiError'
  }
}

interface ErrorPayload {
  code?: ApiErrorCode
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      ...init,
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/json',
        ...init?.headers,
      },
    })
  } catch {
    throw new ApiError(0, 'SERVICE_UNAVAILABLE')
  }

  if (!response.ok) {
    const payload = (await response.json().catch(() => ({}))) as ErrorPayload
    const fallbackCode = response.status === 429 ? 'RATE_LIMITED' : 'UNKNOWN'
    throw new ApiError(response.status, payload.code ?? fallbackCode)
  }

  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export interface AuthClient {
  login(email: string, password: string): Promise<User>
  me(): Promise<User>
  logout(): Promise<void>
}

export const authApi: AuthClient = {
  login(email, password) {
    return request<User>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },
  me() {
    return request<User>('/api/auth/me')
  },
  logout() {
    return request<void>('/api/auth/logout', { method: 'POST' })
  },
}
