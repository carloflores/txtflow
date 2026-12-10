export class ApiError extends Error {
  status: number
  code: string

  constructor(message: string, status: number, code = 'request_failed') {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

type FetchOptions = RequestInit & {
  skipJsonHeader?: boolean
  timeoutMs?: number
}

function readCookie(name: string): string | null {
  const escapedName = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = document.cookie.match(new RegExp(`(?:^|; )${escapedName}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : null
}

function messageFromPayload(payload: unknown, fallback: string): { message: string; code: string } {
  if (typeof payload === 'object' && payload !== null) {
    if ('error' in payload && typeof payload.error === 'object' && payload.error !== null) {
      const error = payload.error as { code?: unknown; message?: unknown }
      return {
        message: typeof error.message === 'string' ? error.message : fallback,
        code: typeof error.code === 'string' ? error.code : 'request_failed',
      }
    }
    if ('detail' in payload) {
      const detail = (payload as { detail?: unknown }).detail
      if (typeof detail === 'string') {
        return { message: detail, code: 'request_failed' }
      }
    }
  }
  if (typeof payload === 'string' && payload.trim()) {
    return { message: payload, code: 'request_failed' }
  }
  return { message: fallback, code: 'request_failed' }
}

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const headers = new Headers(options.headers)
  const method = (options.method ?? 'GET').toUpperCase()
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), options.timeoutMs ?? 15000)

  if (!options.skipJsonHeader && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }

  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method) && !headers.has('X-CSRF-Token')) {
    const csrfToken = readCookie('txtflow_csrf')
    if (csrfToken) {
      headers.set('X-CSRF-Token', csrfToken)
    }
  }

  if (path.startsWith('/api')) {
    const workspaceId = localStorage.getItem('txtflow_workspace_id')
    if (workspaceId && !headers.has('X-Workspace-Id')) {
      headers.set('X-Workspace-Id', workspaceId)
    }
  }

  try {
    const response = await fetch(path, {
      credentials: 'include',
      ...options,
      headers,
      signal: controller.signal,
    })

    if (response.status === 204) {
      return undefined as T
    }

    const contentType = response.headers.get('content-type') ?? ''
    const isJson = contentType.includes('application/json')
    const payload = isJson ? await response.json() : await response.text()

    if (!response.ok) {
      const { message, code } = messageFromPayload(
        payload,
        `Request failed with status ${response.status}`,
      )
      throw new ApiError(message, response.status, code)
    }

    return payload as T
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError('The request timed out. Check your connection and try again.', 0, 'timeout')
    }
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}
