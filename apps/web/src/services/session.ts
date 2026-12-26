import { reactive } from 'vue'

import { ApiError, apiFetch } from './api'
import { resetPlugins } from './pluginState'

export type UserProfile = {
  id: string
  name: string
  email: string
  emailVerified: boolean
  emailVerifiedAt: string | null
  createdAt: string
}

export type Workspace = {
  id: string
  name: string
  slug: string
  isPersonal: boolean
  role: string | null
  createdAt: string
}

export type AuthPayload = {
  user: UserProfile
  workspace: Workspace
  workspaces: Workspace[]
}

export const sessionState = reactive<{
  ready: boolean
  loading: boolean
  error: string
  user: UserProfile | null
  workspace: Workspace | null
  workspaces: Workspace[]
}>({
  ready: false,
  loading: false,
  error: '',
  user: null,
  workspace: null,
  workspaces: [],
})

export function applySession(payload: AuthPayload | null) {
  sessionState.user = payload?.user ?? null
  sessionState.workspace = payload?.workspace ?? null
  sessionState.workspaces = payload?.workspaces ?? []
  sessionState.ready = true

  if (payload?.workspace) {
    localStorage.setItem('txtflow_workspace_id', payload.workspace.id)
  } else {
    localStorage.removeItem('txtflow_workspace_id')
  }
}

function hasSessionHint() {
  // The CSRF cookie is issued with the session cookie and is readable by JS.
  // Public pages can avoid an unauthenticated /api/auth/me probe when it is absent.
  return document.cookie
    .split(';')
    .map((item) => item.trim())
    .some((item) => item.startsWith('txtflow_csrf='))
}

export async function ensureSession(force = false) {
  if (sessionState.ready && !force) {
    return
  }

  if (!force && !hasSessionHint()) {
    applySession(null)
    return
  }

  sessionState.loading = true
  sessionState.error = ''

  try {
    const payload = await apiFetch<AuthPayload>('/api/auth/me')
    applySession(payload)
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      applySession(null)
    } else {
      sessionState.error = error instanceof Error ? error.message : 'Unable to reach the server.'
      sessionState.ready = true
    }
  } finally {
    sessionState.loading = false
  }
}

export async function logoutSession() {
  await apiFetch('/api/auth/logout', { method: 'POST' })
  applySession(null)
  resetPlugins()
}
