import { ref, type Ref } from 'vue'

import { authApi, type AuthClient, type User } from '@/api/auth'

export type SessionStatus = 'unknown' | 'authenticated' | 'guest'

export interface Session {
  status: Ref<SessionStatus>
  user: Ref<User | null>
  restore(): Promise<void>
  login(email: string, password: string): Promise<void>
  logout(): Promise<void>
}

export function createSession(api: AuthClient = authApi): Session {
  const status = ref<SessionStatus>('unknown')
  const user = ref<User | null>(null)
  let restorePromise: Promise<void> | null = null

  async function restoreRequest(): Promise<void> {
    try {
      user.value = await api.me()
      status.value = 'authenticated'
    } catch {
      user.value = null
      status.value = 'guest'
    }
  }

  function restore(): Promise<void> {
    restorePromise ??= restoreRequest()
    return restorePromise
  }

  async function login(email: string, password: string): Promise<void> {
    user.value = await api.login(email, password)
    status.value = 'authenticated'
    restorePromise = Promise.resolve()
  }

  async function logout(): Promise<void> {
    try {
      await api.logout()
    } finally {
      user.value = null
      status.value = 'guest'
      restorePromise = Promise.resolve()
    }
  }

  return { status, user, restore, login, logout }
}

const session = createSession()

export function useSession(): Session {
  return session
}
