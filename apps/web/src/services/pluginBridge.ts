import { ApiError, apiFetch } from './api'
import { downloadTextFile, type Plugin } from './plugins'

export type PluginBridgeContext = {
  navigate: (page: string) => void
  openMessages: (phoneNumber: string) => void
}

type Params = Record<string, unknown>

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

function asObject(value: unknown): Params {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    return {}
  }
  return value as Params
}

function requireText(value: unknown, label: string, maxLength: number): string {
  if (typeof value !== 'string' || !value.trim()) {
    throw new ApiError(`${label} is required.`, 400, 'invalid_request')
  }
  if (value.length > maxLength) {
    throw new ApiError(`${label} is too long.`, 400, 'invalid_request')
  }
  return value
}

function optionalText(value: unknown, label: string, maxLength: number): string | undefined {
  if (value === undefined || value === null || value === '') return undefined
  return requireText(value, label, maxLength)
}

function optionalInteger(
  value: unknown,
  label: string,
  minimum: number,
  maximum: number,
): number | undefined {
  if (value === undefined || value === null || value === '') return undefined
  const parsed = typeof value === 'number' ? value : Number(value)
  if (!Number.isInteger(parsed) || parsed < minimum || parsed > maximum) {
    throw new ApiError(`${label} must be between ${minimum} and ${maximum}.`, 400, 'invalid_request')
  }
  return parsed
}

function requireRecordId(value: unknown): string {
  const id = requireText(value, 'Record id', 36)
  if (!UUID_RE.test(id)) {
    throw new ApiError('Record id is invalid.', 400, 'invalid_request')
  }
  return id
}

function requireCollection(plugin: Plugin, value: unknown): string {
  const name = requireText(value, 'Collection', 40)
  if (!plugin.collections.some((collection) => collection.name === name)) {
    throw new ApiError('Collection not found.', 404, 'not_found')
  }
  return name
}

function requirePermission(plugin: Plugin, permission: string) {
  if (!plugin.permissions.includes(permission)) {
    throw new ApiError(
      'This plugin does not have permission to use that capability.',
      403,
      'forbidden',
    )
  }
}

function recordsPath(plugin: Plugin, collection: string, suffix = '') {
  return `/api/plugins/${encodeURIComponent(plugin.id)}/records/${encodeURIComponent(
    collection,
  )}${suffix}`
}

async function listRecords(plugin: Plugin, params: Params) {
  const collection = requireCollection(plugin, params.collection)
  const query = new URLSearchParams()
  const q = optionalText(params.q, 'Search query', 100)
  if (q) query.set('q', q)
  const sort = optionalText(params.sort, 'Sort', 64)
  if (sort) query.set('sort', sort)
  const limit = optionalInteger(params.limit, 'Limit', 1, 200)
  if (limit !== undefined) query.set('limit', String(limit))
  const offset = optionalInteger(params.offset, 'Offset', 0, 100000)
  if (offset !== undefined) query.set('offset', String(offset))

  if (params.filter !== undefined && params.filter !== null) {
    if (typeof params.filter !== 'object' || Array.isArray(params.filter)) {
      throw new ApiError('Filter must be an object.', 400, 'invalid_request')
    }
    const entries = Object.entries(params.filter as Record<string, unknown>)
    if (entries.length > 10) {
      throw new ApiError('Filter may contain at most 10 fields.', 400, 'invalid_request')
    }
    for (const [, value] of entries) {
      if (value !== null && typeof value === 'object') {
        throw new ApiError('Filter values must be scalars.', 400, 'invalid_request')
      }
    }
    query.set('filter', JSON.stringify(params.filter))
  }

  const suffix = query.toString() ? `?${query.toString()}` : ''
  return apiFetch(recordsPath(plugin, collection, suffix))
}

async function createManyRecords(plugin: Plugin, params: Params) {
  const collection = requireCollection(plugin, params.collection)
  if (!Array.isArray(params.items) || params.items.length < 1 || params.items.length > 500) {
    throw new ApiError('items must contain between 1 and 500 records.', 400, 'invalid_request')
  }
  const items = params.items.map((item) => asObject(item))
  return apiFetch(recordsPath(plugin, collection, '/bulk'), {
    method: 'POST',
    body: JSON.stringify({ items }),
  })
}

async function deleteManyRecords(plugin: Plugin, params: Params) {
  const collection = requireCollection(plugin, params.collection)
  if (!Array.isArray(params.ids) || params.ids.length < 1 || params.ids.length > 500) {
    throw new ApiError('ids must contain between 1 and 500 records.', 400, 'invalid_request')
  }
  const ids = params.ids.map((id) => requireRecordId(id))
  return apiFetch(recordsPath(plugin, collection, '/bulk-delete'), {
    method: 'POST',
    body: JSON.stringify({ ids }),
  })
}

export async function handlePluginRequest(
  plugin: Plugin,
  method: string,
  rawParams: unknown,
  context: PluginBridgeContext,
): Promise<unknown> {
  const params = asObject(rawParams)

  switch (method) {
    case 'records.list':
      return listRecords(plugin, params)
    case 'records.get': {
      const collection = requireCollection(plugin, params.collection)
      const id = requireRecordId(params.id)
      return apiFetch(recordsPath(plugin, collection, `/${id}`))
    }
    case 'records.create': {
      const collection = requireCollection(plugin, params.collection)
      return apiFetch(recordsPath(plugin, collection), {
        method: 'POST',
        body: JSON.stringify({ data: asObject(params.data) }),
      })
    }
    case 'records.update': {
      const collection = requireCollection(plugin, params.collection)
      const id = requireRecordId(params.id)
      return apiFetch(recordsPath(plugin, collection, `/${id}`), {
        method: 'PATCH',
        body: JSON.stringify({ data: asObject(params.data) }),
      })
    }
    case 'records.delete': {
      const collection = requireCollection(plugin, params.collection)
      const id = requireRecordId(params.id)
      return apiFetch(recordsPath(plugin, collection, `/${id}`), { method: 'DELETE' })
    }
    case 'records.createMany':
      return createManyRecords(plugin, params)
    case 'records.deleteMany':
      return deleteManyRecords(plugin, params)
    case 'messages.send': {
      requirePermission(plugin, 'messages:send')
      const payload: Record<string, string> = {
        to: requireText(params.to, 'Recipient', 32),
        body: requireText(params.body, 'Message', 4096),
      }
      const deviceId = optionalText(params.deviceId, 'Device id', 36)
      if (deviceId) {
        if (!UUID_RE.test(deviceId)) {
          throw new ApiError('Device id is invalid.', 400, 'invalid_request')
        }
        payload.deviceId = deviceId
      }
      const clientMessageId = optionalText(params.clientMessageId, 'Client message id', 64)
      if (clientMessageId) payload.clientMessageId = clientMessageId
      return apiFetch(`/api/plugins/${encodeURIComponent(plugin.id)}/actions/send-message`, {
        method: 'POST',
        body: JSON.stringify(payload),
      })
    }
    case 'devices.list': {
      requirePermission(plugin, 'devices:read')
      return apiFetch(`/api/plugins/${encodeURIComponent(plugin.id)}/actions/devices`)
    }
    case 'ui.navigate': {
      const page = optionalText(params.page, 'Page', 40) || ''
      if (page && !plugin.navigation.some((item) => item.page === page)) {
        throw new ApiError('Unknown plugin page.', 404, 'not_found')
      }
      context.navigate(page)
      return { page }
    }
    case 'ui.openMessages': {
      requirePermission(plugin, 'messages:send')
      const phoneNumber = requireText(params.to, 'Recipient', 32)
      context.openMessages(phoneNumber)
      return { phoneNumber }
    }
    case 'ui.download': {
      const filename = optionalText(params.filename, 'Filename', 120) || 'plugin-download.txt'
      const content = requireText(params.content, 'File content', 4 * 1024 * 1024)
      const mimeType = optionalText(params.mimeType, 'MIME type', 100) || 'text/plain;charset=utf-8'
      downloadTextFile(filename, content, mimeType)
      return { ok: true }
    }
    case 'ui.copy': {
      const text = requireText(params.text, 'Text', 100000)
      try {
        await navigator.clipboard.writeText(text)
      } catch {
        throw new ApiError('The browser blocked clipboard access.', 400, 'clipboard_unavailable')
      }
      return { ok: true }
    }
    default:
      throw new ApiError('Unknown plugin request.', 400, 'unknown_method')
  }
}
