<script setup lang="ts">
import {
  ArrowDownLeft,
  ArrowUpRight,
  CircleAlert,
  MessageSquare,
  RefreshCw,
  RotateCcw,
  Search,
  Send,
  Smartphone,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import UiStatus from '../components/ui/UiStatus.vue'
import { fetchDevices, type Device } from '../services/devices'
import { formatRelative } from '../services/display'
import { fetchMessages, retryMessage, sendMessage, type Message } from '../services/messages'

type Filter = 'all' | 'inbound' | 'outbound'

const devices = ref<Device[]>([])
const messages = ref<Message[]>([])
const loading = ref(true)
const refreshing = ref(false)
const sending = ref(false)
const retryingId = ref('')
const filter = ref<Filter>('all')
const query = ref('')
const error = ref('')
const notice = ref('')
const lastUpdated = ref<Date | null>(null)
const form = ref({ phoneNumber: '', body: '', deviceId: '' })
let refreshTimer: number | undefined

const onlineDevices = computed(() => devices.value.filter((device) => device.active).length)
const filteredMessages = computed(() => {
  const term = query.value.trim().toLowerCase()
  return messages.value.filter((message) => {
    if (filter.value !== 'all' && message.direction !== filter.value) return false
    if (!term) return true
    return (
      message.phoneNumber.toLowerCase().includes(term) ||
      message.body.toLowerCase().includes(term)
    )
  })
})
const segments = computed(() => Math.max(1, Math.ceil(form.value.body.length / 160)))
const canSend = computed(
  () => form.value.phoneNumber.trim().length > 0 && form.value.body.trim().length > 0,
)

async function loadData(silent = false) {
  if (refreshing.value) return
  if (!silent) loading.value = true
  refreshing.value = true
  error.value = ''
  try {
    const [nextDevices, nextMessages] = await Promise.all([
      fetchDevices(),
      fetchMessages({ limit: 100 }),
    ])
    devices.value = nextDevices
    messages.value = nextMessages
    if (!form.value.deviceId && nextDevices.length) {
      form.value.deviceId = nextDevices[0].id
    }
    lastUpdated.value = new Date()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load messages.'
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

async function submit() {
  if (!canSend.value || sending.value) return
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
    notice.value = `Queued ${message.id.slice(0, 8)}. It will send when a gateway claims it.`
    await loadData(true)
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
    const queued = await retryMessage(message.id)
    notice.value = `Queued retry ${queued.id.slice(0, 8)}.`
    await loadData(true)
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to retry the message.'
  } finally {
    retryingId.value = ''
  }
}

onMounted(async () => {
  await loadData()
  refreshTimer = window.setInterval(() => loadData(true), 15000)
})

onBeforeUnmount(() => {
  if (refreshTimer) window.clearInterval(refreshTimer)
})
</script>

<template>
  <WorkspaceShell
    title="Messages"
    eyebrow="Inbox"
    description="Compose from the web, follow delivery, and retry anything that fails."
  >
    <template #actions>
      <span v-if="lastUpdated" class="ui-live">
        <span class="ui-live-dot" />
        Live · {{ formatRelative(lastUpdated.toISOString()) }}
      </span>
      <button class="ui-btn ui-btn--secondary" type="button" :disabled="refreshing" @click="loadData(true)">
        <RefreshCw :size="15" :class="{ 'ui-spin': refreshing }" />
        {{ refreshing ? 'Refreshing' : 'Refresh' }}
      </button>
    </template>

    <div class="ui-content">
      <div v-if="error" class="ui-notice ui-notice--error">
        <CircleAlert :size="17" />
        <span>{{ error }}</span>
      </div>
      <div v-if="notice" class="ui-notice ui-notice--success">
        <span>{{ notice }}</span>
      </div>

      <div class="ui-messages-layout">
        <aside class="ui-compose">
          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Compose</p>
                <h2 class="ui-card-title">New message</h2>
                <p class="ui-card-subtitle">{{ onlineDevices }} of {{ devices.length }} gateways online.</p>
              </div>
              <span class="ui-stat-icon"><Send :size="17" /></span>
            </div>
            <div class="ui-card-body">
              <form class="ui-form" @submit.prevent="submit">
                <label class="ui-field">
                  <span class="ui-label">Phone number</span>
                  <input
                    v-model="form.phoneNumber"
                    class="ui-input"
                    type="tel"
                    inputmode="tel"
                    placeholder="+639171234567"
                    autocomplete="off"
                  />
                </label>
                <label class="ui-field">
                  <span class="ui-label">Gateway</span>
                  <select v-model="form.deviceId" class="ui-select">
                    <option value="">Any available gateway</option>
                    <option v-for="device in devices" :key="device.id" :value="device.id">
                      {{ device.name }}{{ device.active ? ' · online' : ' · idle' }}
                    </option>
                  </select>
                </label>
                <label class="ui-field">
                  <span class="ui-label">Message</span>
                  <textarea
                    v-model="form.body"
                    class="ui-textarea"
                    rows="5"
                    maxlength="4096"
                    placeholder="Your appointment is confirmed for 10:30 AM."
                  />
                </label>
                <div class="ui-between">
                  <p class="ui-help">Sent from the gateway phone's own SIM.</p>
                  <span :class="['ui-counter', form.body.length > 160 && 'is-over']">
                    {{ form.body.length }}/160 · {{ segments }} segment{{ segments === 1 ? '' : 's' }}
                  </span>
                </div>
                <button class="ui-btn ui-btn--primary ui-btn--wide" type="submit" :disabled="sending || !canSend">
                  <span v-if="sending" class="ui-spinner" />
                  <Send v-else :size="15" />
                  {{ sending ? 'Queueing...' : 'Queue message' }}
                </button>
              </form>
              <div class="ui-notice ui-notice--info" style="margin-top: 14px; padding: 10px 11px">
                <Smartphone :size="15" />
                <span>Messages wait in the queue until a paired phone claims them.</span>
              </div>
            </div>
          </section>
        </aside>

        <section class="ui-card ui-feed">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Message feed</p>
              <h2 class="ui-card-title">All traffic</h2>
              <p class="ui-card-subtitle">
                {{ filteredMessages.length }} message{{ filteredMessages.length === 1 ? '' : 's' }} shown
              </p>
            </div>
            <span class="ui-chip ui-chip--neutral">{{ messages.length }} total</span>
          </div>

          <div class="ui-feed-toolbar">
            <div class="ui-feed-toolbar-left">
              <div class="ui-segmented">
                <button
                  v-for="option in (['all', 'inbound', 'outbound'] as Filter[])"
                  :key="option"
                  :class="['ui-segment', filter === option && 'is-active']"
                  type="button"
                  @click="filter = option"
                >
                  {{ option === 'all' ? 'All' : option === 'inbound' ? 'Inbound' : 'Outbound' }}
                </button>
              </div>
            </div>
            <div class="ui-feed-toolbar-right">
              <label class="ui-search">
                <Search :size="15" />
                <input v-model="query" class="ui-input" type="search" placeholder="Search messages" />
              </label>
            </div>
          </div>

          <div v-if="loading" class="ui-loading-card">
            <UiSkeleton width="100%" height="52px" />
            <UiSkeleton width="100%" height="52px" />
            <UiSkeleton width="100%" height="52px" />
          </div>

          <div v-else-if="!filteredMessages.length" class="ui-card-body">
            <UiEmpty
              :title="messages.length ? 'No messages match' : 'No messages yet'"
              :text="
                messages.length
                  ? 'Try a different direction or search term.'
                  : 'Queue a message from the composer to start the conversation.'
              "
            >
              <template #icon><MessageSquare :size="22" /></template>
            </UiEmpty>
          </div>

          <div v-else class="ui-message-list">
            <article
              v-for="message in filteredMessages"
              :key="message.id"
              class="ui-message-row"
            >
              <span :class="['ui-message-icon', message.direction === 'outbound' && 'is-out']">
                <ArrowDownLeft v-if="message.direction === 'inbound'" :size="16" />
                <ArrowUpRight v-else :size="16" />
              </span>
              <div class="ui-message-main">
                <div class="ui-message-phone">
                  {{ message.phoneNumber }}
                  <UiStatus :status="message.status" />
                </div>
                <p class="ui-message-preview">{{ message.body }}</p>
                <p v-if="message.failureCode" class="ui-message-error">
                  {{ message.errorMessage || message.failureCode }}
                </p>
                <p v-if="message.attempts > 1" class="ui-help">
                  Attempt {{ message.attempts }} · {{ message.deviceName || 'Any gateway' }}
                </p>
              </div>
              <div class="ui-message-side">
                <span class="ui-message-time">{{ formatRelative(message.createdAt) }}</span>
                <span class="ui-faint" style="font-size: 9.5px">
                  {{ message.deviceName || 'Any gateway' }}
                </span>
                <button
                  v-if="message.direction === 'outbound' && message.status === 'failed'"
                  class="ui-btn ui-btn--secondary ui-btn--sm"
                  type="button"
                  :disabled="retryingId === message.id"
                  @click="retry(message)"
                >
                  <RotateCcw :size="13" />
                  {{ retryingId === message.id ? 'Retrying...' : 'Retry' }}
                </button>
              </div>
            </article>
          </div>
        </section>
      </div>
    </div>
  </WorkspaceShell>
</template>
