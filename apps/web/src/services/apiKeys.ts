import { apiFetch } from './api'

export type ApiKey = {
  id: string
  name: string
  prefix: string
  lastFour: string
  scopes: string[]
  lastUsedAt: string | null
  revokedAt: string | null
  createdAt: string
}

export type CreatedApiKey = ApiKey & {
  key: string
}

export function fetchApiKeys() {
  return apiFetch<ApiKey[]>('/api/api-keys')
}

export function createApiKey(name: string) {
  return apiFetch<CreatedApiKey>('/api/api-keys', {
    method: 'POST',
    body: JSON.stringify({ name }),
  })
}

export function revokeApiKey(keyId: string) {
  return apiFetch<void>(`/api/api-keys/${keyId}`, { method: 'DELETE' })
}
