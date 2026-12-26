<script setup lang="ts">
import {
  ArrowRight,
  Check,
  CircleAlert,
  CircleCheck,
  Clipboard,
  Download,
  QrCode,
  RefreshCw,
  Smartphone,
} from '@lucide/vue'
import QRCode from 'qrcode'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import { siteLink } from '../config'
import UiStatus from '../components/ui/UiStatus.vue'
import {
  createPairingCode,
  fetchDevices,
  fetchPairingStatus,
  type Device,
  type PairingCode,
} from '../services/devices'
import { formatRelative } from '../services/display'

const devices = ref<Device[]>([])
const loading = ref(true)
const starting = ref(false)
const pairing = ref<PairingCode | null>(null)
const qrDataUrl = ref('')
const error = ref('')
const copied = ref('')
const now = ref(Date.now())

let pollTimer: number | undefined
let clockTimer: number | undefined
let copyTimer: number | undefined

const secondsLeft = computed(() => {
  if (!pairing.value) return 0
  return Math.max(0, Math.ceil((new Date(pairing.value.expiresAt).getTime() - now.value) / 1000))
})
const expiryLabel = computed(() => {
  const seconds = secondsLeft.value
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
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
  try {
    const code = await createPairingCode()
    pairing.value = code
    qrDataUrl.value = await QRCode.toDataURL(code.qrPayload, {
      width: 640,
      margin: 1,
      errorCorrectionLevel: 'M',
      color: { dark: '#0b0d12', light: '#ffffff' },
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
    if (status.status === 'paired') {
      stopTimers()
      await loadDevices()
      pairing.value = null
    } else if (status.status === 'expired') {
      stopTimers()
    }
  } catch {
    // Keep polling; transient network failures should not kill onboarding.
  }
}

async function copyCode() {
  if (!pairing.value) return
  await navigator.clipboard.writeText(pairing.value.code)
  copied.value = 'code'
  if (copyTimer) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copied.value = ''
  }, 2200)
}

async function refresh() {
  loading.value = true
  error.value = ''
  try {
    await loadDevices()
    if (!devices.value.length && !pairing.value) {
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
    title="Connect phone"
    eyebrow="Setup"
    description="Pair the Android gateway once. The server takes care of the rest."
  >
    <template #actions>
      <button class="ui-btn ui-btn--secondary" type="button" :disabled="loading" @click="refresh">
        <RefreshCw :size="15" :class="{ 'ui-spin': loading }" />
        {{ loading ? 'Refreshing' : 'Refresh' }}
      </button>
      <a class="ui-btn ui-btn--secondary" :href="siteLink('/download/')" target="_blank" rel="noreferrer">
        <Download :size="15" />
        Install guide
      </a>
      <button v-if="devices.length && !pairing" class="ui-btn ui-btn--primary" type="button" :disabled="starting" @click="startPairing">
        <Smartphone :size="15" />
        Add another phone
      </button>
    </template>

    <div class="ui-content">
      <div v-if="error" class="ui-notice ui-notice--error">
        <CircleAlert :size="17" />
        <span>{{ error }}</span>
      </div>

      <div v-if="loading" class="ui-onboarding-grid">
        <section class="ui-card ui-loading-card">
          <div class="ui-skeleton" style="height: 280px" />
        </section>
        <section class="ui-card ui-loading-card">
          <div class="ui-skeleton" style="height: 200px" />
        </section>
      </div>

      <div v-else-if="devices.length && !pairing" class="ui-onboarding-grid">
        <section class="ui-success-card">
          <div class="ui-success-icon"><CircleCheck :size="23" /></div>
          <div>
            <h2 class="ui-success-title">Phone connected</h2>
            <p class="ui-success-text">
              {{ activeDevice?.name || 'Your gateway' }} is paired and ready. Send a test
              message or review its configuration.
            </p>
          </div>
          <div class="ui-device-list">
            <div class="ui-device-row">
              <span :class="['ui-device-avatar', activeDevice?.active && 'is-online']">
                <Smartphone :size="17" :stroke-width="1.8" />
                <span :class="['ui-device-status', activeDevice?.active && 'is-online']" />
              </span>
              <span class="ui-device-copy">
                <span class="ui-device-name">{{ activeDevice?.name }}</span>
                <span class="ui-device-sub">{{ activeDevice?.phoneNumber || 'Phone number not reported' }}</span>
              </span>
              <UiStatus :status="activeDevice?.active ? 'online' : 'offline'" />
            </div>
          </div>
          <div class="ui-banner-actions" style="margin-top: 0">
            <router-link class="ui-btn ui-btn--primary" to="/messages">Send a test SMS</router-link>
            <router-link class="ui-btn ui-btn--secondary" to="/devices">View devices</router-link>
            <button class="ui-btn ui-btn--ghost" type="button" @click="startPairing">
              Add another phone
            </button>
          </div>
        </section>

        <aside class="ui-stack" style="gap: 16px">
          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Next</p>
                <h2 class="ui-card-title">What to do now</h2>
                <p class="ui-card-subtitle">A few things that make the gateway useful.</p>
              </div>
            </div>
            <div class="ui-card-body">
              <div class="ui-checklist">
                <div class="ui-check-item">
                  <span class="ui-check-icon is-done"><Check :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Pair the phone</span>
                    <span class="ui-check-text">The hard part is done.</span>
                  </span>
                </div>
                <div class="ui-check-item">
                  <span class="ui-check-icon">2</span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Send a test message</span>
                    <span class="ui-check-text">Confirm the SIM and delivery status.</span>
                  </span>
                </div>
                <div class="ui-check-item">
                  <span class="ui-check-icon">3</span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Set a preferred SIM</span>
                    <span class="ui-check-text">Choose the sender from the Devices page.</span>
                  </span>
                </div>
              </div>
            </div>
            <div class="ui-card-footer">
              <span class="ui-faint">Last seen {{ formatRelative(activeDevice?.lastSeenAt || null) }}</span>
              <router-link class="ui-link" to="/devices">Manage devices</router-link>
            </div>
          </section>

          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Status</p>
                <h2 class="ui-card-title">Gateway online</h2>
                <p class="ui-card-subtitle">
                  {{ activeDevice?.serviceRunning ? 'The service is running on the phone.' : 'The service is paused on the phone.' }}
                </p>
              </div>
              <UiStatus :status="activeDevice?.active ? 'online' : 'offline'" />
            </div>
            <div class="ui-card-body">
              <div class="ui-notice ui-notice--info">
                <CircleAlert :size="15" />
                <span>Background checks are limited by Android to about every 15 minutes when the app is closed.</span>
              </div>
            </div>
          </section>
        </aside>
      </div>

      <div v-else-if="pairing" class="ui-onboarding-grid">
        <section class="ui-card ui-qr-card">
          <div class="ui-qr-head">
            <div>
              <p class="ui-card-kicker">Pairing code</p>
              <h2 class="ui-card-title">Scan this with the gateway app</h2>
              <p class="ui-card-subtitle">One-time code · expires after 10 minutes.</p>
            </div>
            <span v-if="secondsLeft > 0" class="ui-chip ui-chip--warning">
              Expires in {{ expiryLabel }}
            </span>
            <span v-else class="ui-chip ui-chip--danger">Expired</span>
          </div>

          <div v-if="secondsLeft === 0" class="ui-notice ui-notice--warning">
            <CircleAlert :size="16" />
            <span>This code expired. Create a new one to keep pairing.</span>
            <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" :disabled="starting" @click="startPairing">
              New code
            </button>
          </div>

          <div class="ui-qr-card-body">
            <div class="ui-qr-meta">
              <div class="ui-qr-frame">
                <img v-if="qrDataUrl" :src="qrDataUrl" alt="Pairing QR code" class="ui-qr-image" />
              </div>
              <div class="ui-qr-code">{{ pairing.code }}</div>
              <p class="ui-help" style="text-align: center">
                Scan the QR on another screen, or type this code on the same phone.
              </p>
              <div class="ui-qr-actions">
                <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" @click="copyCode">
                  <Clipboard :size="13" />
                  {{ copied === 'code' ? 'Copied' : 'Copy code' }}
                </button>
                <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" :disabled="starting" @click="startPairing">
                  <RefreshCw :size="13" />
                  New code
                </button>
              </div>
            </div>

            <div class="ui-steps">
              <div class="ui-step-item">
                <span class="ui-step-number">1</span>
                <span class="ui-step-copy">
                  <span class="ui-step-title">Install the gateway</span>
                  <span class="ui-step-text">
                    Download the signed APK. Allow installs from your browser if Android asks.
                  </span>
                </span>
              </div>
              <div class="ui-step-item">
                <span class="ui-step-number">2</span>
                <span class="ui-step-copy">
                  <span class="ui-step-title">Scan or enter the code</span>
                  <span class="ui-step-text">
                    Use the QR on another screen, or enter <strong>{{ pairing.code }}</strong> on the same phone.
                  </span>
                </span>
              </div>
              <div class="ui-step-item">
                <span class="ui-step-number">3</span>
                <span class="ui-step-copy">
                  <span class="ui-step-title">Grant permissions</span>
                  <span class="ui-step-text">
                    SMS send/receive, phone/SIM access, and notifications. No default-SMS role.
                  </span>
                </span>
              </div>
              <div class="ui-step-item">
                <span class="ui-step-number">4</span>
                <span class="ui-step-copy">
                  <span class="ui-step-title">Send a test</span>
                  <span class="ui-step-text">The dashboard will guide you to a test message.</span>
                </span>
              </div>
            </div>
          </div>
        </section>

        <aside class="ui-stack" style="gap: 16px">
          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Before you start</p>
                <h2 class="ui-card-title">What you need</h2>
              </div>
              <span class="ui-stat-icon"><QrCode :size="17" /></span>
            </div>
            <div class="ui-card-body">
              <div class="ui-checklist">
                <div class="ui-check-item">
                  <span class="ui-check-icon"><Smartphone :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">An Android phone</span>
                    <span class="ui-check-text">Android 8 or newer, with an active SIM.</span>
                  </span>
                </div>
                <div class="ui-check-item">
                  <span class="ui-check-icon"><Download :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">The gateway app</span>
                    <span class="ui-check-text">Signed APK from the download page.</span>
                  </span>
                </div>
                <div class="ui-check-item">
                  <span class="ui-check-icon"><Check :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Your normal messages app</span>
                    <span class="ui-check-text">TxtFlow runs beside it, not instead of it.</span>
                  </span>
                </div>
              </div>
              <a class="ui-btn ui-btn--primary ui-btn--wide" :href="siteLink('/download/')" target="_blank" rel="noreferrer" style="margin-top: 14px">
                <Download :size="15" />
                Install the gateway
              </a>
            </div>
          </section>

          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Same phone?</p>
                <h2 class="ui-card-title">Enter the code</h2>
                <p class="ui-card-subtitle">Open TxtFlow Gateway and choose “Enter a code manually”.</p>
              </div>
            </div>
            <div class="ui-card-body">
              <div class="ui-qr-code" style="text-align: center">{{ pairing.code }}</div>
              <p class="ui-help" style="text-align: center; margin-top: 6px">
                The code expires in {{ expiryLabel }}.
              </p>
            </div>
          </section>
        </aside>
      </div>

      <div v-else class="ui-card">
        <div class="ui-empty">
          <div class="ui-empty-icon"><QrCode :size="22" /></div>
          <h3 class="ui-empty-title">No pairing code yet</h3>
          <p class="ui-empty-text">Create a code to connect an Android phone to this workspace.</p>
          <button class="ui-btn ui-btn--primary" type="button" :disabled="starting" @click="startPairing">
            Create a pairing code
            <ArrowRight :size="14" />
          </button>
        </div>
      </div>
    </div>
  </WorkspaceShell>
</template>
