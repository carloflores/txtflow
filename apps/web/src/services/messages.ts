import { apiFetch } from './api'

export type Message = {
  id: string
  direction: 'inbound' | 'outbound'
  status: string
  phoneNumber: string
  body: string
  deviceId: string | null
  deviceName: string | null
  failureCode: string | null
  errorMessage: string | null
  attempts: number
  occurredAt: string
  queuedAt: string | null
  sentAt: string | null
  deliveredAt: string | null
  failedAt: string | null
  createdAt: string
  updatedAt: string
  retryOfId: string | null
  metadata: Record<string, unknown> | null
}

export type ThreadLastMessage = {
  id: string
  direction: 'inbound' | 'outbound'
  status: string
  body: string
  occurredAt: string
}

export type MessageThread = {
  phoneNumber: string
  contactId: string | null
  contactName: string | null
  messageCount: number
  lastInboundAt: string | null
  lastOutboundAt: string | null
  lastMessage: ThreadLastMessage
}

export type ContactDirectoryEntry = {
  id: string
  name: string
  phoneNumber: string
}

export function fetchMessages(params: {
  direction?: 'inbound' | 'outbound'
  status?: string
  limit?: number
} = {}) {
  const query = new URLSearchParams()
  if (params.direction) query.set('direction', params.direction)
  if (params.status) query.set('status', params.status)
  if (params.limit) query.set('limit', String(params.limit))
  const suffix = query.toString() ? `?${query.toString()}` : ''
  return apiFetch<Message[]>(`/api/messages${suffix}`)
}

export function fetchThreads(limit = 100) {
  return apiFetch<MessageThread[]>(`/api/messages/threads?limit=${limit}`)
}

export function fetchThread(phoneNumber: string, limit = 200) {
  return apiFetch<Message[]>(
    `/api/messages/threads/${encodeURIComponent(phoneNumber)}?limit=${limit}`,
  )
}

export function fetchContactDirectory() {
  return apiFetch<ContactDirectoryEntry[]>('/api/messages/contact-directory')
}

export function fetchMessage(messageId: string) {
  return apiFetch<Message>(`/api/messages/${messageId}`)
}

export function sendMessage(payload: {
  phoneNumber: string
  body: string
  deviceId?: string | null
}) {
  return apiFetch<Message>('/api/messages', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function retryMessage(messageId: string) {
  return apiFetch<Message>(`/api/messages/${messageId}/retry`, { method: 'POST' })
}
