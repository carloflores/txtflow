<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import { fetchDevices, type Device } from '../services/devices'
import { formatRelative, statusClass, titleCase, truncate } from '../services/display'
import { fetchMessages, type Message } from '../services/messages'
import { sessionState } from '../services/session'

const devices = ref<Device[]>([])
const messages = ref<Message[]>([])
const loading = ref(true)
const error = ref('')
let refreshTimer: number | undefined

const activeDevices = computed(() => devices.value.filter((device) => device.active))
const queued = computed(
  () => messages.value.filter((message) => ['queued', 'fetched'].includes(message.status)).length,
)
const failed = computed(() => messages.value.filter((message) => message.status === 'failed').length)
const delivered = computed(
  () => messages.value.filter((message) => ['sent', 'delivered'].includes(message.status)).length,
)
const recentMessages = computed(() => messages.value.slice(0, 8))
const hasDevices = computed(() => devices.value.length > 0)

async function loadData() {
  error.value = ''
  try {
    const [nextDevices, nextMessages] = await Promise.all([
      fetchDevices(),
      fetchMessages({ limit: 50 }),
    ])
    devices.value = nextDevices
    messages.value = nextMessages
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load the dashboard.'
  } finally {
    loading.value = false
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
    title="Overview"
    description="Your gateway, recent traffic, and the next step to get running."
    aside-position="end"
  >
    <template #header-actions>
      <button class="crm-button crm-button-secondary" type="button" :disabled="loading" @click="loadData">
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
    </template>

    <template #aside>
      <div class="crm-panel-section">
        <p class="crm-section-kicker">Workspace</p>
        <h2 class="crm-section-title">{{ sessionState.workspace?.name }}</h2>
        <div class="crm-stat-list">
          <div class="crm-stat-row">
            <span>Plan</span>
            <strong>Free beta</strong>
          </div>
          <div class="crm-stat-row">
            <span>Devices</span>
            <strong>{{ devices.length }}</strong>
          </div>
          <div class="crm-stat-row">
            <span>Online</span>
            <strong>{{ activeDevices.length }}</strong>
          </div>
        </div>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Gateway</p>
        <h2 class="crm-section-title">Devices</h2>
        <div v-if="!devices.length" class="crm-empty">No phone connected yet.</div>
        <div v-else class="crm-mini-stack">
          <router-link
            v-for="device in devices.slice(0, 3)"
            :key="device.id"
            class="crm-list-row crm-list-link"
            to="/devices"
          >
            <div>
              <strong>{{ device.name }}</strong>
              <p>{{ device.phoneNumber || 'Phone number unknown' }}</p>
            </div>
            <span :class="['status-pill', device.active ? 'is-success' : 'is-muted']">
              {{ device.active ? 'Online' : 'Idle' }}
            </span>
          </router-link>
        </div>
        <router-link class="crm-text-link" to="/onboarding">Connect another phone</router-link>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Developers</p>
        <h2 class="crm-section-title">Send via API</h2>
        <p class="crm-copy-muted">Create a key and call <code>POST /v1/messages</code>.</p>
        <router-link class="crm-button crm-button-secondary" to="/api-keys">
          Manage API keys
        </router-link>
      </div>
    </template>

    <div class="crm-page-stack">
      <p v-if="error" class="crm-inline-error">{{ error }}</p>

      <section v-if="!loading && !hasDevices" class="crm-card">
        <p class="crm-section-kicker">Get started</p>
        <h2 class="crm-section-title">Connect your first phone</h2>
        <p class="crm-copy-muted">
          Pair the Android gateway with a QR code. It takes about two minutes and does
          not change your normal messaging app.
        </p>
        <div class="crm-form-actions">
          <router-link class="crm-button" to="/onboarding">Connect a phone</router-link>
          <router-link class="crm-button crm-button-secondary" to="/download">
            Installation guide
          </router-link>
        </div>
      </section>

      <section class="metric-grid">
        <div class="metric-card">
          <span>Online devices</span>
          <strong>{{ activeDevices.length }}/{{ devices.length }}</strong>
        </div>
        <div class="metric-card">
          <span>Queued</span>
          <strong>{{ queued }}</strong>
        </div>
        <div class="metric-card">
          <span>Sent or delivered</span>
          <strong>{{ delivered }}</strong>
        </div>
        <div class="metric-card">
          <span>Failed</span>
          <strong>{{ failed }}</strong>
        </div>
      </section>

      <section class="crm-card-grid">
        <article class="crm-card">
          <div class="crm-card-head">
            <div>
              <p class="crm-section-kicker">Traffic</p>
              <h2 class="crm-section-title">Recent messages</h2>
            </div>
            <router-link class="crm-text-link" to="/messages">Open messages</router-link>
          </div>

          <div v-if="!recentMessages.length" class="crm-empty">
            No messages yet. Connect a phone and send a test.
          </div>
          <div v-else class="message-list">
            <div
              v-for="message in recentMessages"
              :key="message.id"
              :class="['message-row', message.direction === 'inbound' ? 'is-inbound' : 'is-outbound']"
            >
              <div class="message-meta">
                <strong>{{ message.direction === 'inbound' ? 'Inbound' : 'Outbound' }}</strong>
                <span>{{ message.phoneNumber }}</span>
                <span>{{ formatRelative(message.createdAt) }}</span>
              </div>
              <div>
                <p class="message-body">{{ truncate(message.body, 140) }}</p>
                <p v-if="message.errorMessage" class="message-error">{{ message.errorMessage }}</p>
              </div>
              <div class="message-actions">
                <span :class="['status-pill', statusClass(message.status)]">
                  {{ titleCase(message.status) }}
                </span>
                <span class="muted">{{ message.deviceName || 'Any gateway' }}</span>
              </div>
            </div>
          </div>
        </article>

        <article class="crm-card">
          <div class="crm-card-head">
            <div>
              <p class="crm-section-kicker">Devices</p>
              <h2 class="crm-section-title">Gateway health</h2>
            </div>
            <router-link class="crm-text-link" to="/devices">Manage</router-link>
          </div>

          <div v-if="!devices.length" class="crm-empty">No gateway has checked in yet.</div>
          <div v-else class="crm-list">
            <router-link
              v-for="device in devices"
              :key="device.id"
              class="crm-list-row crm-list-link"
              to="/devices"
            >
              <div>
                <strong>{{ device.name }}</strong>
                <p>{{ device.phoneNumber || 'Phone number unknown' }}</p>
              </div>
              <div class="crm-row-meta">
                <span>{{ device.batteryLevel != null ? `${device.batteryLevel}%` : 'Battery unknown' }}</span>
                <span>{{ formatRelative(device.lastSeenAt) }}</span>
              </div>
            </router-link>
          </div>
        </article>
      </section>
    </div>
  </WorkspaceShell>
</template>
