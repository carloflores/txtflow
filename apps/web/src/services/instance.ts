import { reactive } from 'vue'

import { apiFetch } from './api'

type InstancePayload = {
  name: string
  version: string
  signupOpen: boolean
}

export const instanceState = reactive<{
  ready: boolean
  loading: boolean
  name: string
  version: string
  signupOpen: boolean
}>({
  ready: false,
  loading: false,
  name: 'TxtFlow',
  version: '',
  signupOpen: true,
})

export async function ensureInstance(force = false) {
  if (instanceState.ready && !force) return

  instanceState.loading = true
  try {
    const payload = await apiFetch<InstancePayload>('/api/instance')
    instanceState.name = payload.name || 'TxtFlow'
    instanceState.version = payload.version
    instanceState.signupOpen = Boolean(payload.signupOpen)
  } catch {
    // The login page still needs to render if the API is unreachable. The signup
    // request will surface the real error.
    instanceState.signupOpen = true
  } finally {
    instanceState.ready = true
    instanceState.loading = false
  }
}
