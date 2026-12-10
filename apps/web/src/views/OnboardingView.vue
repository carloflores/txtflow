<script setup lang="ts">
import QRCode from 'qrcode'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import {
  createPairingCode,
  fetchDevices,
  fetchPairingStatus,
  type Device,
  type PairingCode,
  type PairingStatus,
} from '../services/devices'
import { formatRelative } from '../services/display'

const devices = ref<Device[]>([])
const loading = ref(true)
const pairing = ref<PairingCode | null>(null)
const pairingStatus = ref<PairingStatus | null>(null)
const qrDataUrl = ref('')
const deviceName = ref('')
const error = ref('')
const starting = ref(false)
const now = ref(Date.now())

let pollTimer: number | undefined
let clockTimer: number | undefined

const secondsLeft = computed(() => {
  if (!pairing.value) return 0
  return Math.max(0, Math.ceil((new Date(pairing.value.expiresAt).getTime() - now.value) / 1000))
})

const activeDevice = computed(() => devices.value.find((device) => device.active) || devices.value[0])

function stopTimers() {
  if (pollTimer) window.clearInterval(pollTimer)
  if (clockTimer) window.clearInterval(clockTimer)
  pollTimer = undefined
  clockTimer = undefined
}

async function loadDevices() {
  devices.value = await fetchDevices()
}

async function startPairing() {
  stopTimers()
  error.value = ''
  starting.value = true
  pairingStatus.value = null
  try {
    const code = await createPairingCode(deviceName.value.trim() || undefined)
    pairing.value = code
    qrDataUrl.value = await QRCode.toDataURL(code.qrPayload, {
      width: 560,
      margin: 1,
      errorCorrectionLevel: 'M',
      color: { dark: '#111111', light: '#ffffff' },
    })
    now.value = Date.now()
    clockTimer = window.setInterval(() => {
      now.value = Date.now()
      if (secondsLeft.value === 0) stopTimers()
    }, 1000)
    pollTimer = window.setInterval(checkPairing, 2000)
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to create a pairing code.'
  } finally {
    starting.value = false
  }
}

async function checkPairing() {
  if (!pairing.value) return
  try {
    const status = await fetchPairingStatus(pairing.value.id)
    pairingStatus.value = status
    if (status.status === 'paired') {
      stopTimers()
      await loadDevices()
    } else if (status.status === 'expired') {
      stopTimers()
    }
  } catch {
    // Keep polling; transient network errors should not kill onboarding.
  }
}

async function copyCode() {
  if (!pairing.value) return
  await navigator.clipboard.writeText(pairing.value.code)
}

async function refresh() {
  loading.value = true
  error.value = ''
  try {
    await loadDevices()
    if (!devices.value.length) {
      await startPairing()
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load devices.'
  } finally {
    loading.value = false
  }
}

onMounted(refresh)
onBeforeUnmount(stopTimers)
</script>

<template>
  <WorkspaceShell
    title="Connect your phone"
    description="Pair the Android gateway once. The server takes care of the rest."
  >
    <template #header-actions>
      <button class="crm-button crm-button-secondary" type="button" :disabled="loading" @click="refresh">
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
    </template>

    <template #aside>
      <div class="crm-panel-section">
        <p class="crm-section-kicker">Before you start</p>
        <h2 class="crm-section-title">What you need</h2>
        <div class="crm-mini-stack">
          <div class="crm-list-row">
            <div>
              <strong>An Android phone</strong>
              <p>Android 8 or newer, with an active SIM.</p>
            </div>
          </div>
          <div class="crm-list-row">
            <div>
              <strong>The gateway app</strong>
              <p>The signed APK is the next build. This page will link to it.</p>
            </div>
          </div>
          <div class="crm-list-row">
            <div>
              <strong>Your existing messaging app</strong>
              <p>TxtFlow runs beside it. It does not replace it.</p>
            </div>
          </div>
        </div>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Install</p>
        <h2 class="crm-section-title">Android gateway</h2>
        <p class="crm-copy-muted">Install help and Play Protect notes live on the download page.</p>
        <router-link class="crm-button crm-button-secondary" to="/download">
          Open install page
        </router-link>
      </div>
    </template>

    <div class="crm-page-stack">
      <p v-if="error" class="crm-inline-error">{{ error }}</p>

      <div v-if="loading" class="crm-card">
        <p class="crm-empty">Loading device state...</p>
      </div>

      <div v-else-if="devices.length && !pairing" class="crm-card">
        <div class="row-between">
          <div>
            <p class="crm-section-kicker">Connected</p>
            <h2 class="crm-section-title">{{ activeDevice?.name || 'Android gateway' }}</h2>
            <p class="crm-copy-muted">
              {{ activeDevice?.active ? 'Online now' : 'Last seen ' + formatRelative(activeDevice?.lastSeenAt || null) }}
            </p>
          </div>
          <span :class="['status-pill', activeDevice?.active ? 'is-success' : 'is-muted']">
            {{ activeDevice?.active ? 'Online' : 'Offline' }}
          </span>
        </div>

        <div class="crm-form" style="margin-top: 18px">
          <label>
            <span>Add another phone (optional)</span>
            <input v-model="deviceName" type="text" placeholder="Front desk phone" />
          </label>
          <button class="crm-button" type="button" :disabled="starting" @click="startPairing">
            {{ starting ? 'Creating code...' : 'Create a pairing code' }}
          </button>
        </div>

        <div class="crm-form-actions" style="margin-top: 18px">
          <router-link class="crm-button" to="/dashboard">Open dashboard</router-link>
          <router-link class="crm-button crm-button-secondary" to="/devices">Manage devices</router-link>
        </div>
      </div>

      <div v-else-if="pairing" class="crm-card">
        <div class="row-between" style="margin-bottom: 20px">
          <div>
            <p class="crm-section-kicker">Pairing code</p>
            <h2 class="crm-section-title">
              {{ pairingStatus?.status === 'paired' ? 'Phone connected' : 'Scan this with the gateway app' }}
            </h2>
          </div>
          <span v-if="pairingStatus?.status === 'paired'" class="status-pill is-success">Paired</span>
          <span v-else-if="secondsLeft > 0" class="status-pill is-warning">
            Expires in {{ Math.floor(secondsLeft / 60) }}:{{ String(secondsLeft % 60).padStart(2, '0') }}
          </span>
          <span v-else class="status-pill is-danger">Expired</span>
        </div>

        <div v-if="pairingStatus?.status === 'paired'" class="crm-card" style="background: var(--green-soft)">
          <h3 style="margin-top: 0">The phone is connected.</h3>
          <p class="crm-copy-muted">
            {{ pairingStatus.device?.name || 'Your gateway' }} is ready. Send a test message from the dashboard.
          </p>
          <div class="crm-form-actions">
            <router-link class="crm-button" to="/messages">Send a test SMS</router-link>
            <router-link class="crm-button crm-button-secondary" to="/devices">View device</router-link>
          </div>
        </div>

        <div v-else class="pairing-grid">
          <div class="pairing-qr-card">
            <img v-if="qrDataUrl" :src="qrDataUrl" alt="Pairing QR code" />
            <p class="muted" style="margin: 0">Open the app and scan this code.</p>
            <div class="pairing-code">{{ pairing.code }}</div>
            <div class="inline-form">
              <button class="crm-button crm-button-secondary" type="button" @click="copyCode">
                Copy code
              </button>
              <button class="crm-button crm-button-secondary" type="button" :disabled="starting" @click="startPairing">
                New code
              </button>
            </div>
          </div>

          <div class="pairing-steps">
            <div class="pairing-step">
              <span class="pairing-step-number">1</span>
              <div class="pairing-step-body">
                <h3>Install the gateway</h3>
                <p>Download and install the signed APK. Allow installs from your browser if Android asks.</p>
              </div>
            </div>
            <div class="pairing-step">
              <span class="pairing-step-number">2</span>
              <div class="pairing-step-body">
                <h3>Scan or enter the code</h3>
                <p>
                  On another phone, scan the QR. On the same phone, open the app and enter
                  <strong>{{ pairing.code }}</strong>.
                </p>
              </div>
            </div>
            <div class="pairing-step">
              <span class="pairing-step-number">3</span>
              <div class="pairing-step-body">
                <h3>Grant permissions</h3>
                <p>SMS send/receive, phone state for SIM selection, and notifications. No default-SMS role.</p>
              </div>
            </div>
            <div class="pairing-step">
              <span class="pairing-step-number">4</span>
              <div class="pairing-step-body">
                <h3>Send a test</h3>
                <p>Once paired, the dashboard will offer a test message.</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-else class="crm-card">
        <p class="crm-empty">No pairing code yet.</p>
        <button class="crm-button" type="button" :disabled="starting" @click="startPairing">
          Create a pairing code
        </button>
      </div>
    </div>
  </WorkspaceShell>
</template>
