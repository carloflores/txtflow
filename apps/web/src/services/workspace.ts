import { apiFetch } from './api'
import type { Workspace } from './session'

export function renameWorkspace(name: string) {
  return apiFetch<Workspace>('/api/workspace', {
    method: 'PATCH',
    body: JSON.stringify({ name }),
  })
}
