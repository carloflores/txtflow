import { apiFetch } from './api'

export type PluginNavItem = {
  label: string
  icon: string
  page: string
}

export type PluginField = {
  key: string
  label: string
  type: string
  required: boolean
  searchable: boolean
  unique: boolean
  maxLength: number | null
  options: string[]
}

export type PluginCollection = {
  name: string
  label: string | null
  fields: PluginField[]
}

export type PluginManifest = {
  schemaVersion: number
  id: string
  name: string
  version: string
  description: string
  author: string
  icon: string
  homepage: string | null
  permissions: string[]
  collections: PluginCollection[]
  navigation: PluginNavItem[]
  ui: { entry: string }
}

export type Plugin = {
  id: string
  name: string
  version: string
  description: string
  author: string
  icon: string
  homepage: string | null
  source: string
  enabled: boolean
  permissions: string[]
  navigation: PluginNavItem[]
  collections: PluginCollection[]
  ui: { entry: string }
  installedAt: string
  updatedAt: string
}

export type PluginStoreEntry = {
  id: string
  name: string
  version: string
  description: string
  author: string
  icon: string
  permissions: string[]
  installed: boolean
  installedVersion: string | null
  updateAvailable: boolean
}

export type PluginBundle = {
  manifest: PluginManifest
  files: Record<string, string>
}

export type PluginBundlePayload = PluginBundle & {
  enabled?: boolean
}

export function fetchPlugins() {
  return apiFetch<Plugin[]>('/api/plugins')
}

export function fetchPluginStore() {
  return apiFetch<PluginStoreEntry[]>('/api/plugins/store')
}

export function installPlugin(id: string) {
  return apiFetch<Plugin>('/api/plugins/install', {
    method: 'POST',
    body: JSON.stringify({ id }),
  })
}

export function setPluginEnabled(id: string, enabled: boolean) {
  return apiFetch<Plugin>(`/api/plugins/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    body: JSON.stringify({ enabled }),
  })
}

export function updatePlugin(id: string) {
  return apiFetch<Plugin>(`/api/plugins/${encodeURIComponent(id)}/update`, {
    method: 'POST',
  })
}

export function uninstallPlugin(id: string) {
  return apiFetch<void>(`/api/plugins/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

export function fetchPluginBundle(id: string) {
  return apiFetch<PluginBundle>(`/api/plugins/${encodeURIComponent(id)}/bundle`)
}

export function savePluginBundle(id: string, bundle: PluginBundlePayload) {
  return apiFetch<Plugin>(
    `/api/plugins/${encodeURIComponent(id)}/bundle`,
    {
      method: 'PUT',
      body: JSON.stringify(bundle),
    },
  )
}

export function createPluginBundle(payload: PluginBundlePayload) {
  return apiFetch<Plugin>('/api/plugins', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function importPluginBundle(payload: PluginBundlePayload) {
  return apiFetch<Plugin>('/api/plugins/import', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function permissionDescription(permission: string) {
  switch (permission) {
    case 'messages:send':
      return 'Queue SMS messages through your Android gateway.'
    case 'devices:read':
      return 'See your gateway names, numbers, and online state.'
    default:
      return permission
  }
}

export function sourceLabel(source: string) {
  switch (source) {
    case 'bundled':
      return 'Official'
    case 'studio':
      return 'Local build'
    case 'import':
      return 'Imported'
    default:
      return source
  }
}

export function downloadTextFile(filename: string, content: string, mimeType: string) {
  const safeName =
    filename
      .replace(/[\\/:*?"<>|\u0000-\u001f]/g, '-')
      .replace(/^\.+/, '')
      .trim() || 'download.txt'
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = safeName
  anchor.rel = 'noopener'
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export async function downloadPluginBundle(id: string) {
  const bundle = await fetchPluginBundle(id)
  downloadTextFile(
    `${bundle.manifest.id}-${bundle.manifest.version}.txtflow-plugin.json`,
    JSON.stringify(bundle, null, 2),
    'application/json;charset=utf-8',
  )
}
