<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import {
  deleteDevice,
  fetchDevices,
  updateDevice,
  type Device,
} from '../services/devices'
import { formatDate, formatRelative } from '../services/display'

const devices = ref<Device[]>([])
const loading = ref(true)
const savingId = ref('')
const error = ref('')
const notice = ref('')
const nameDrafts = ref<Record<string, string>>({})
const pollingDrafts = ref<Record<string, number>>({})
const simDrafts = ref<Record<string, number | null>>({})
let refreshTimer: number | undefined

const pollingOptions = [15, 30, 60, 120, 360, 1440]

function syncDrafts() {
  const names: Record<string, string> = {}
  const polling: Record<string, number> = {}
  const sims: Record<string, number | null> = {}
  for (const device of devices.value) {
    names[device.id] = device.name
    polling[device.id] = device.pollingIntervalMinutes
    sims[device.id] = device.preferredSimSubscriptionId
  }
  nameDrafts.value = names
  pollingDrafts.value = polling
  simDrafts.value = sims
}

async function loadData() {
  error.value = ''
  try {
    devices.value = await fetchDevices()
    syncDrafts()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load devices.'
  } finally {
    loading.value = false
  }
}

async function save(device: Device) {
  savingId.value = device.id
  error.value = ''
  notice.value = ''
  try {
    const updated = await updateDevice(device.id, {
      name: nameDrafts.value[device.id],
      pollingIntervalMinutes: pollingDrafts.value[device.id],
      preferredSimSubscriptionId: simDrafts.value[device.id] ?? null,
    })
    devices.value = devices.value.map((item) => (item.id === updated.id ? updated : item))
    syncDrafts()
    notice.value = `Saved ${updated.name}.`
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to update the device.'
  } finally {
    savingId.value = ''
  }
}

async function remove(device: Device) {
  if (!window.confirm(`Remove ${device.name}? Its token will stop working immediately.`)) {
    return
  }
  savingId.value = device.id
  error.value = ''
  notice.value = ''
  try {
    await deleteDevice(device.id)
    devices.value = devices.value.filter((item) => item.id !== device.id)
    syncDrafts()
    notice.value = 'Device removed.'
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to remove the device.'
  } finally {
    savingId.value = ''
  }
}

onMounted(async () => {
  await loadData()
  refreshTimer = window.setInterval(loadData, 20000)
})

onBeforeUnmount(() => {
  if (refreshTimer) window.clearInterval(refreshTimer)
})
</script>

<template>
  <WorkspaceShell
    title="Devices"
    description="Pair phones, see their health, and control the configuration they receive."
  >
    <template #header-actions>
      <div class="crm-form-actions">
        <router-link class="crm-button" to="/onboarding">Connect a phone</router-link>
        <button class="crm-button crm-button-secondary" type="button" :disabled="loading" @click="loadData">
          {{ loading ? 'Refreshing...' : 'Refresh' }}
        </button>
      </div>
    </template>

    <template #aside>
      <div class="crm-panel-section">
        <p class="crm-section-kicker">Fleet</p>
        <h2 class="crm-section-title">Device count</h2>
        <div class="crm-stat-list">
          <div class="crm-stat-row">
            <span>Connected</span>
            <strong>{{ devices.length }}</strong>
          </div>
          <div class="crm-stat-row">
            <span>Online now</span>
            <strong>{{ devices.filter((device) => device.active).length }}</strong>
          </div>
        </div>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">How it works</p>
        <h2 class="crm-section-title">Server-driven configuration</h2>
        <p class="crm-copy-muted">
          Changes here are picked up by the gateway on its next heartbeat or config
          request. The app never needs a rebuild.
        </p>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Troubleshooting</p>
        <h2 class="crm-section-title">Device not updating?</h2>
        <p class="crm-copy-muted">
          Ask the phone to open TxtFlow Gateway and tap “Check now”. Background polling
          is limited by Android to 15 minutes when the app is closed.
        </p>
      </div>
    </template>

    <div class="crm-page-stack">
      <p v-if="error" class="crm-inline-error">{{ error }}</p>
      <p v-if="notice" class="feedback success">{{ notice }}</p>

      <div v-if="loading" class="crm-card">
        <p class="crm-empty">Loading devices...</p>
      </div>

      <div v-else-if="!devices.length" class="crm-card">
        <p class="crm-section-kicker">No devices</p>
        <h2 class="crm-section-title">Connect your first phone</h2>
        <p class="crm-copy-muted">
          Install the Android gateway and pair it with a QR code. The dashboard will
          show its SIM, battery, app version, and delivery status.
        </p>
        <router-link class="crm-button" to="/onboarding">Connect a phone</router-link>
      </div>

      <div v-else class="stack-md">
        <article v-for="device in devices" :key="device.id" class="device-card">
          <div class="device-card-head">
            <div>
              <h3>{{ device.name }}</h3>
              <p>{{ device.phoneNumber || 'Phone number not reported' }}</p>
            </div>
            <div class="crm-form-actions">
              <span :class="['status-pill', device.active ? 'is-success' : 'is-muted']">
                {{ device.active ? 'Online' : 'Offline' }}
              </span>
              <span v-if="device.serviceRunning" class="status-pill is-success">Service running</span>
              <span v-else class="status-pill is-warning">Service paused</span>
            </div>
          </div>

          <div class="device-metrics">
            <div>
              <span>App version</span>
              <strong>{{ device.appVersion || 'Unknown' }}</strong>
            </div>
            <div>
              <span>Battery</span>
              <strong>{{ device.batteryLevel != null ? `${device.batteryLevel}%` : 'Unknown' }}</strong>
            </div>
            <div>
              <span>Network</span>
              <strong>{{ device.networkType || 'Unknown' }}</strong>
            </div>
            <div>
              <span>Last seen</span>
              <strong>{{ formatRelative(device.lastSeenAt) }}</strong>
            </div>
            <div>
              <span>Last poll</span>
              <strong>{{ formatRelative(device.lastPollAt) }}</strong>
            </div>
            <div>
              <span>Paired</span>
              <strong>{{ formatDate(device.createdAt) }}</strong>
            </div>
          </div>

          <div v-if="device.sims?.length" class="device-metrics">
            <div v-for="sim in device.sims" :key="sim.subscriptionId">
              <span>SIM {{ (sim.slotIndex ?? 0) + 1 }}</span>
              <strong>{{ sim.label || sim.carrierName || `Subscription ${sim.subscriptionId}` }}</strong>
            </div>
          </div>

          <div class="device-actions">
            <div class="inline-form">
              <input
                v-model="nameDrafts[device.id]"
                type="text"
                aria-label="Device name"
                placeholder="Device name"
              />
              <select v-model.number="pollingDrafts[device.id]" aria-label="Polling interval">
                <option v-for="minutes in pollingOptions" :key="minutes" :value="minutes">
                  Every {{ minutes }} min
                </option>
              </select>
              <select v-model="simDrafts[device.id]" aria-label="Preferred SIM">
                <option :value="null">Prefer any SIM / default</option>
                <option
                  v-for="sim in device.sims || []"
                  :key="sim.subscriptionId"
                  :value="sim.subscriptionId"
                >
                  {{ sim.label || sim.carrierName || `Subscription ${sim.subscriptionId}` }}
                </option>
              </select>
              <button
                class="crm-button"
                type="button"
                :disabled="savingId === device.id"
                @click="save(device)"
              >
                {{ savingId === device.id ? 'Saving...' : 'Save' }}
              </button>
            </div>
            <button
              class="crm-button crm-button-secondary"
              type="button"
              :disabled="savingId === device.id"
              @click="remove(device)"
            >
              Remove
            </button>
          </div>

          <p
            v-if="device.permissions && Object.values(device.permissions).some((value) => !value)"
            class="crm-copy-muted"
          >
            One or more permissions are missing on the phone. Open TxtFlow Gateway and
            complete the permissions checklist.
          </p>
        </article>
      </div>
    </div>
  </WorkspaceShell>
</template>
