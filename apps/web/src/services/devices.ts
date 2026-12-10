import { apiFetch } from './api'

export type DeviceSim = {
  subscriptionId: number
  slotIndex: number | null
  label: string | null
  carrierName: string | null
  phoneNumber: string | null
}

export type Device = {
  id: string
  name: string
  platform: string
  appVersion: string | null
  phoneNumber: string | null
  serviceRunning: boolean
  isOnline: boolean
  active: boolean
  batteryLevel: number | null
  networkType: string | null
  permissions: Record<string, boolean> | null
  sims: DeviceSim[] | null
  selectedSimSubscriptionId: number | null
  preferredSimSubscriptionId: number | null
  pollingIntervalMinutes: number
  configVersion: number
  lastSeenAt: string | null
  lastPollAt: string | null
  revokedAt: string | null
  createdAt: string
}

export type PairingCode = {
  id: string
  code: string
  qrPayload: string
  pairingUrl: string
  expiresAt: string
  expiresInSeconds: number
}

export type PairingStatus = {
  id: string
  status: 'pending' | 'paired' | 'expired'
  expiresAt: string
  device: Device | null
}

export type DeviceUpdate = {
  name?: string
  pollingIntervalMinutes?: number
  preferredSimSubscriptionId?: number | null
}

export function fetchDevices() {
  return apiFetch<Device[]>('/api/devices')
}

export function createPairingCode(deviceName?: string) {
  return apiFetch<PairingCode>('/api/devices/pairing-codes', {
    method: 'POST',
    body: JSON.stringify(deviceName ? { deviceName } : {}),
  })
}

export function fetchPairingStatus(pairingId: string) {
  return apiFetch<PairingStatus>(`/api/devices/pairing-codes/${pairingId}`)
}

export function updateDevice(deviceId: string, payload: DeviceUpdate) {
  return apiFetch<Device>(`/api/devices/${deviceId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export function deleteDevice(deviceId: string) {
  return apiFetch<void>(`/api/devices/${deviceId}`, { method: 'DELETE' })
}
