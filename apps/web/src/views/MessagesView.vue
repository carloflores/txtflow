<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import { fetchDevices, type Device } from '../services/devices'
import {
  formatDate,
  formatRelative,
  statusClass,
  titleCase,
} from '../services/display'
import { fetchMessages, retryMessage, sendMessage, type Message } from '../services/messages'

type Filter = 'all' | 'inbound' | 'outbound'

const devices = ref<Device[]>([])
const messages = ref<Message[]>([])
const loading = ref(true)
const sending = ref(false)
const retryingId = ref('')
const filter = ref<Filter>('all')
const error = ref('')
const notice = ref('')
const form = ref({ phoneNumber: '', body: '', deviceId: '' })
let refreshTimer: number | undefined

const filteredMessages = computed(() => {
  if (filter.value === 'all') return messages.value
  return messages.value.filter((message) => message.direction === filter.value)
})

const onlineDevices = computed(() => devices.value.filter((device) => device.active))

async function loadData() {
  error.value = ''
  try {
    const [nextDevices, nextMessages] = await Promise.all([
      fetchDevices(),
      fetchMessages({ limit: 100 }),
    ])
    devices.value = nextDevices
    messages.value = nextMessages
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load messages.'
  } finally {
    loading.value = false
  }
}

async function submit() {
  error.value = ''
  notice.value = ''
  sending.value = true
  try {
    const message = await sendMessage({
      phoneNumber: form.value.phoneNumber,
      body: form.value.body,
      deviceId: form.value.deviceId || null,
    })
    form.value.body = ''
    notice.value = `Queued message ${message.id.slice(0, 8)}.`
    await loadData()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to queue the message.'
  } finally {
    sending.value = false
  }
}

async function retry(message: Message) {
  retryingId.value = message.id
  error.value = ''
  notice.value = ''
  try {
    const retryMessageResult = await retryMessage(message.id)
    notice.value = `Queued retry ${retryMessageResult.id.slice(0, 8)}.`
    await loadData()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to retry the message.'
  } finally {
    retryingId.value = ''
  }
}

function setFilter(next: Filter) {
  filter.value = next
}

onMounted(async () => {
  await loadData()
  refreshTimer = window.setInterval(loadData, 15000)
})

onBeforeUnmount(() => {
  if (refreshTimer) window.clearInterval(refreshTimer)
})
</script>

<template>
  <WorkspaceShell
    title="Messages"
    description="Send from the web, watch delivery, and retry visible failures."
  >
    <template #header-actions>
      <button class="crm-button crm-button-secondary" type="button" :disabled="loading" @click="loadData">
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
    </template>

    <template #aside>
      <div class="crm-panel-section">
        <p class="crm-section-kicker">Compose</p>
        <h2 class="crm-section-title">Queue an SMS</h2>
        <form class="crm-form" @submit.prevent="submit">
          <label>
            <span>Phone number</span>
            <input v-model="form.phoneNumber" type="tel" placeholder="+639171234567" />
          </label>
          <label>
            <span>Gateway</span>
            <select v-model="form.deviceId">
              <option value="">Any available gateway</option>
              <option v-for="device in devices" :key="device.id" :value="device.id">
                {{ device.name }}{{ device.active ? ' · online' : ' · idle' }}
              </option>
            </select>
          </label>
          <label>
            <span>Message</span>
            <textarea v-model="form.body" rows="5" maxlength="4096" placeholder="Your appointment is confirmed for 10:30 AM." />
          </label>
          <button class="crm-button" type="submit" :disabled="sending">
            {{ sending ? 'Queueing...' : 'Queue message' }}
          </button>
        </form>
        <p class="crm-copy-muted" style="margin-top: 10px">
          {{ onlineDevices.length }} gateway{{ onlineDevices.length === 1 ? '' : 's' }} online.
          Messages wait in the queue until a phone claims them.
        </p>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Developers</p>
        <h2 class="crm-section-title">Prefer code?</h2>
        <p class="crm-copy-muted">Use an API key with <code>POST /v1/messages</code>.</p>
        <router-link class="crm-button crm-button-secondary" to="/api-keys">API keys</router-link>
      </div>
    </template>

    <div class="crm-page-stack">
      <p v-if="error" class="crm-inline-error">{{ error }}</p>
      <p v-if="notice" class="feedback success">{{ notice }}</p>

      <div class="row-between">
        <div class="tab-row" style="margin-bottom: 0">
          <button
            v-for="option in (['all', 'inbound', 'outbound'] as Filter[])"
            :key="option"
            :class="['tab-button', filter === option && 'is-active']"
            type="button"
            @click="setFilter(option)"
          >
            {{ titleCase(option) }}
          </button>
        </div>
        <span class="muted">{{ filteredMessages.length }} shown</span>
      </div>

      <div v-if="loading" class="crm-card">
        <p class="crm-empty">Loading messages...</p>
      </div>

      <div v-else-if="!filteredMessages.length" class="crm-card">
        <p class="crm-empty">No messages yet. Queue one from the composer.</p>
      </div>

      <div v-else class="message-list">
        <article
          v-for="message in filteredMessages"
          :key="message.id"
          :class="['message-row', message.direction === 'inbound' ? 'is-inbound' : 'is-outbound']"
        >
          <div class="message-meta">
            <strong>{{ message.direction === 'inbound' ? 'Inbound' : 'Outbound' }}</strong>
            <span>{{ message.phoneNumber }}</span>
            <span>{{ formatRelative(message.createdAt) }}</span>
            <span>{{ message.deviceName || 'Any gateway' }}</span>
          </div>
          <div>
            <p class="message-body">{{ message.body }}</p>
            <p v-if="message.failureCode" class="message-error">
              {{ titleCase(message.failureCode) }}<template v-if="message.errorMessage"> · {{ message.errorMessage }}</template>
            </p>
            <p v-if="message.attempts > 1" class="muted">Attempt {{ message.attempts }}</p>
          </div>
          <div class="message-actions">
            <span :class="['status-pill', statusClass(message.status)]">
              {{ titleCase(message.status) }}
            </span>
            <span class="muted">{{ formatDate(message.createdAt) }}</span>
            <button
              v-if="message.direction === 'outbound' && message.status === 'failed'"
              class="crm-button crm-button-secondary"
              type="button"
              :disabled="retryingId === message.id"
              @click="retry(message)"
            >
              {{ retryingId === message.id ? 'Retrying...' : 'Retry' }}
            </button>
          </div>
        </article>
      </div>
    </div>
  </WorkspaceShell>
</template>
