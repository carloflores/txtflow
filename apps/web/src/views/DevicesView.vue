<script setup lang="ts">
import {
  BatteryMedium,
  CircleAlert,
  Pencil,
  Plus,
  RefreshCw,
  Signal,
  Smartphone,
  Trash2,
  Wifi,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import { siteLink } from '../config'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiMetric from '../components/ui/UiMetric.vue'
import UiModal from '../components/ui/UiModal.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import UiStatus from '../components/ui/UiStatus.vue'
import {
  deleteDevice,
  fetchDevices,
  updateDevice,
  type Device,
  type DeviceSim,
} from '../services/devices'
import { formatDate, formatRelative } from '../services/display'

const devices = ref<Device[]>([])
const loading = ref(true)
const refreshing = ref(false)
const error = ref('')
const notice = ref('')
const latestVersion = ref('')
let refreshTimer: number | undefined

const selectedDevice = ref<Device | null>(null)
const removeTarget = ref<Device | null>(null)
const saving = ref(false)
const modalError = ref('')
const form = ref({
  name: '',
  pollingIntervalMinutes: 15,
  preferredSimSubscriptionId: null as number | null,
})

const pollingOptions = [15, 30, 60, 120, 360, 1440]

const online = computed(() => devices.value.filter((device) => device.active).length)
const running = computed(() => devices.value.filter((device) => device.serviceRunning).length)
const attention = computed(
  () =>
    devices.value.filter(
      (device) =>
        !device.active ||
        (device.permissions && Object.values(device.permissions).some((value) => !value)),
    ).length,
)

function isOutdated(device: Device) {
  if (!latestVersion.value || !device.appVersion) return false
  return device.appVersion !== latestVersion.value
}

function simName(sim: DeviceSim) {
  const raw = [sim.label, sim.carrierName].filter(Boolean).join(' · ')
  const parts = [...new Set(raw.split(' · ').map((part) => part.trim()).filter(Boolean))]
  return parts.join(' · ') || `SIM ${(sim.slotIndex ?? 0) + 1}`
}

function simLabel(device: Device, subscriptionId: number | null) {
  if (subscriptionId === null) return 'Any SIM / default'
  const sim = device.sims?.find((item) => item.subscriptionId === subscriptionId)
  if (!sim) return `Subscription ${subscriptionId}`
  return simName(sim)
}

async function loadData(silent = false) {
  if (refreshing.value) return
  if (!silent) loading.value = true
  refreshing.value = true
  error.value = ''
  try {
    devices.value = await fetchDevices()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load devices.'
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

async function loadRelease() {
  try {
    const response = await fetch('/releases/android.json', { cache: 'no-store' })
    if (!response.ok) return
    const data = (await response.json()) as { version?: string }
    latestVersion.value = data.version || ''
  } catch {
    latestVersion.value = ''
  }
}

function openEdit(device: Device) {
  selectedDevice.value = device
  modalError.value = ''
  form.value = {
    name: device.name,
    pollingIntervalMinutes: device.pollingIntervalMinutes,
    preferredSimSubscriptionId: device.preferredSimSubscriptionId,
  }
}

async function saveDevice() {
  const device = selectedDevice.value
  if (!device) return
  saving.value = true
  modalError.value = ''
  try {
    const updated = await updateDevice(device.id, {
      name: form.value.name,
      pollingIntervalMinutes: form.value.pollingIntervalMinutes,
      preferredSimSubscriptionId: form.value.preferredSimSubscriptionId,
    })
    devices.value = devices.value.map((item) => (item.id === updated.id ? updated : item))
    notice.value = `Saved ${updated.name}. It will sync on the next heartbeat.`
    selectedDevice.value = null
  } catch (err) {
    modalError.value = err instanceof Error ? err.message : 'Unable to update the device.'
  } finally {
    saving.value = false
  }
}

function askRemove(device: Device) {
  removeTarget.value = device
  modalError.value = ''
}

async function removeDevice() {
  const device = removeTarget.value
  if (!device) return
  saving.value = true
  modalError.value = ''
  try {
    await deleteDevice(device.id)
    devices.value = devices.value.filter((item) => item.id !== device.id)
    notice.value = `${device.name} removed. Its token stops working immediately.`
    removeTarget.value = null
  } catch (err) {
    modalError.value = err instanceof Error ? err.message : 'Unable to remove the device.'
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadData(), loadRelease()])
  refreshTimer = window.setInterval(() => loadData(true), 20000)
})

onBeforeUnmount(() => {
  if (refreshTimer) window.clearInterval(refreshTimer)
})
</script>

<template>
  <WorkspaceShell
    title="Devices"
    eyebrow="Gateways"
    description="Pair phones, inspect health, and control the configuration each gateway receives."
  >
    <template #actions>
      <button class="ui-btn ui-btn--secondary" type="button" :disabled="refreshing" @click="loadData(true)">
        <RefreshCw :size="15" :class="{ 'ui-spin': refreshing }" />
        {{ refreshing ? 'Refreshing' : 'Refresh' }}
      </button>
      <router-link class="ui-btn ui-btn--primary" to="/onboarding">
        <Plus :size="15" />
        Connect phone
      </router-link>
    </template>

    <div class="ui-content">
      <div v-if="error" class="ui-notice ui-notice--error">
        <CircleAlert :size="17" />
        <span>{{ error }}</span>
      </div>
      <div v-if="notice" class="ui-notice ui-notice--success">
        <span>{{ notice }}</span>
      </div>

      <div class="ui-stats">
        <UiMetric
          label="Connected phones"
          :value="devices.length"
          hint="Gateways paired to this workspace"
          :icon="Smartphone"
        />
        <UiMetric
          label="Online now"
          :value="online"
          hint="Reporting within the presence window"
          :icon="Wifi"
          tone="green"
        />
        <UiMetric
          label="Service running"
          :value="running"
          hint="Gateway service enabled on the phone"
          :icon="Signal"
          tone="violet"
        />
        <UiMetric
          label="Need attention"
          :value="attention"
          hint="Offline, missing permission, or outdated"
          :icon="CircleAlert"
          :tone="attention ? 'amber' : 'green'"
        />
      </div>

      <div v-if="loading" class="ui-device-grid">
        <div v-for="index in 2" :key="index" class="ui-loading-card ui-card">
          <UiSkeleton width="42%" height="16px" />
          <UiSkeleton width="64%" height="11px" />
          <UiSkeleton width="100%" height="64px" />
          <UiSkeleton width="100%" height="42px" />
        </div>
      </div>

      <div v-else-if="!devices.length" class="ui-card">
        <UiEmpty
          title="No phones connected"
          text="Install the Android gateway and pair it with a short code. It takes about two minutes."
        >
          <template #icon><Smartphone :size="23" /></template>
          <template #actions>
            <router-link class="ui-btn ui-btn--primary" to="/onboarding">Connect a phone</router-link>
            <a class="ui-btn ui-btn--secondary" :href="siteLink('/download/')" target="_blank" rel="noreferrer">Install guide</a>
          </template>
        </UiEmpty>
      </div>

      <div v-else class="ui-device-grid">
        <article v-for="device in devices" :key="device.id" class="ui-device-card">
          <div class="ui-device-card-head">
            <div class="ui-device-card-title">
              <span :class="['ui-device-avatar', device.active && 'is-online']">
                <Smartphone :size="19" :stroke-width="1.8" />
                <span :class="['ui-device-status', device.active && 'is-online']" />
              </span>
              <div style="min-width: 0">
                <span class="ui-device-card-name">{{ device.name }}</span>
                <span class="ui-device-card-sub">
                  {{ device.phoneNumber || 'Phone number not reported' }}
                </span>
              </div>
            </div>
            <div class="ui-device-card-actions">
              <UiStatus :status="device.active ? 'online' : 'offline'" />
              <button class="ui-icon-btn" type="button" aria-label="Edit device" title="Edit" @click="openEdit(device)">
                <Pencil :size="15" />
              </button>
              <button class="ui-icon-btn" type="button" aria-label="Remove device" title="Remove" @click="askRemove(device)">
                <Trash2 :size="15" />
              </button>
            </div>
          </div>

          <div class="ui-device-metrics">
            <div>
              <span class="ui-metric-label">Battery</span>
              <span class="ui-metric-value">
                {{ device.batteryLevel != null ? `${device.batteryLevel}%` : 'Unknown' }}
              </span>
            </div>
            <div>
              <span class="ui-metric-label">Network</span>
              <span class="ui-metric-value">{{ device.networkType || 'Unknown' }}</span>
            </div>
            <div>
              <span class="ui-metric-label">App version</span>
              <span class="ui-metric-value">{{ device.appVersion || 'Unknown' }}</span>
            </div>
            <div>
              <span class="ui-metric-label">Last seen</span>
              <span class="ui-metric-value">{{ formatRelative(device.lastSeenAt) }}</span>
            </div>
            <div>
              <span class="ui-metric-label">Last poll</span>
              <span class="ui-metric-value">{{ formatRelative(device.lastPollAt) }}</span>
            </div>
            <div>
              <span class="ui-metric-label">Paired</span>
              <span class="ui-metric-value">{{ formatDate(device.createdAt) }}</span>
            </div>
          </div>

          <div v-if="device.sims?.length" class="ui-sim-chips">
            <span
              v-for="sim in device.sims"
              :key="sim.subscriptionId"
              :class="['ui-sim-chip', sim.subscriptionId === device.preferredSimSubscriptionId && 'is-preferred']"
            >
              {{ simName(sim) }}
            </span>
          </div>
          <div v-else class="ui-faint" style="font-size: 10.5px">No SIM cards reported.</div>

          <div v-if="isOutdated(device)" class="ui-notice ui-notice--info" style="padding: 9px 11px">
            <CircleAlert :size="15" />
            <span>App version {{ latestVersion }} is available.</span>
            <a class="ui-link" :href="siteLink('/download/')" target="_blank" rel="noreferrer">Update</a>
          </div>
          <div
            v-else-if="device.permissions && Object.values(device.permissions).some((value) => !value)"
            class="ui-notice ui-notice--warning"
            style="padding: 9px 11px"
          >
            <CircleAlert :size="15" />
            <span>One or more permissions are missing on the phone.</span>
          </div>

          <div class="ui-device-card-footer">
            <span class="ui-muted">
              <BatteryMedium :size="13" style="vertical-align: -2px" />
              {{ device.serviceRunning ? 'Service running' : 'Service paused' }}
              · Preferred {{ simLabel(device, device.preferredSimSubscriptionId) }}
            </span>
            <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" @click="openEdit(device)">
              Edit configuration
            </button>
          </div>
        </article>
      </div>
    </div>

    <UiModal
      :open="selectedDevice !== null"
      title="Edit gateway"
      subtitle="Changes are applied the next time the phone checks in."
      @close="selectedDevice = null"
    >
      <div v-if="modalError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ modalError }}</span>
      </div>
      <div class="ui-form">
        <label class="ui-field">
          <span class="ui-label">Device name</span>
          <input v-model="form.name" class="ui-input" type="text" maxlength="120" />
        </label>
        <div class="ui-form-row">
          <label class="ui-field">
            <span class="ui-label">Polling interval</span>
            <select v-model.number="form.pollingIntervalMinutes" class="ui-select">
              <option v-for="minutes in pollingOptions" :key="minutes" :value="minutes">
                Every {{ minutes }} minutes
              </option>
            </select>
          </label>
          <label class="ui-field">
            <span class="ui-label">Preferred SIM</span>
            <select v-model="form.preferredSimSubscriptionId" class="ui-select">
              <option :value="null">Any SIM / default</option>
              <option
                v-for="sim in selectedDevice?.sims || []"
                :key="sim.subscriptionId"
                :value="sim.subscriptionId"
              >
                {{ simName(sim) }}
              </option>
            </select>
          </label>
        </div>
        <p class="ui-help">
          Background checks are limited by Android to a minimum of 15 minutes. The app
          also checks every 60 seconds while it is open.
        </p>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="selectedDevice = null">Cancel</button>
        <button class="ui-btn ui-btn--primary" type="button" :disabled="saving" @click="saveDevice">
          <span v-if="saving" class="ui-spinner ui-spinner--dark" />
          {{ saving ? 'Saving...' : 'Save changes' }}
        </button>
      </template>
    </UiModal>

    <UiModal
      :open="removeTarget !== null"
      title="Remove this phone?"
      subtitle="The device token is revoked immediately. Queued messages can be sent by another gateway."
      @close="removeTarget = null"
    >
      <div v-if="modalError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ modalError }}</span>
      </div>
      <div class="ui-notice ui-notice--warning">
        <CircleAlert :size="16" />
        <span>
          <strong>{{ removeTarget?.name }}</strong> will stop claiming messages. You can pair
          the phone again later with a new code.
        </span>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="removeTarget = null">Cancel</button>
        <button class="ui-btn ui-btn--danger" type="button" :disabled="saving" @click="removeDevice">
          <span v-if="saving" class="ui-spinner" />
          {{ saving ? 'Removing...' : 'Remove phone' }}
        </button>
      </template>
    </UiModal>
  </WorkspaceShell>
</template>
