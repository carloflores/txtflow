<script setup lang="ts">
import {
  ArrowDownLeft,
  ArrowRight,
  ArrowUpRight,
  Check,
  CircleCheck,
  Clock3,
  KeyRound,
  MessageSquare,
  Plus,
  QrCode,
  RefreshCw,
  Send,
  Smartphone,
  TriangleAlert,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import { siteLink } from '../config'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiMetric from '../components/ui/UiMetric.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import UiStatus from '../components/ui/UiStatus.vue'
import { fetchDevices, type Device } from '../services/devices'
import { formatRelative, truncate } from '../services/display'
import { fetchMessages, type Message } from '../services/messages'

const devices = ref<Device[]>([])
const messages = ref<Message[]>([])
const loading = ref(true)
const refreshing = ref(false)
const error = ref('')
const lastUpdated = ref<Date | null>(null)
let refreshTimer: number | undefined

function dayKey(value: Date) {
  return `${value.getFullYear()}-${value.getMonth()}-${value.getDate()}`
}

const onlineDevices = computed(() => devices.value.filter((device) => device.active).length)
const todayMessages = computed(() => {
  const today = dayKey(new Date())
  return messages.value.filter((message) => {
    const date = new Date(message.createdAt)
    return !Number.isNaN(date.getTime()) && dayKey(date) === today
  }).length
})
const queuedMessages = computed(
  () => messages.value.filter((message) => ['queued', 'fetched'].includes(message.status)).length,
)
const delivery = computed(() => {
  const finalOutbound = messages.value.filter(
    (message) =>
      message.direction === 'outbound' && ['sent', 'delivered', 'failed'].includes(message.status),
  )
  if (!finalOutbound.length) return null
  const successful = finalOutbound.filter((message) =>
    ['sent', 'delivered'].includes(message.status),
  ).length
  return Math.round((successful / finalOutbound.length) * 100)
})
const deliveryHint = computed(() => {
  const failed = messages.value.filter((message) => message.status === 'failed').length
  return failed ? `${failed} failed in recent traffic` : 'No recent failures'
})

const chart = computed(() => {
  const days = Array.from({ length: 7 }, (_, index) => {
    const date = new Date()
    date.setHours(0, 0, 0, 0)
    date.setDate(date.getDate() - (6 - index))
    return { date, inbound: 0, outbound: 0 }
  })
  const byDay = new Map(days.map((day) => [dayKey(day.date), day]))
  for (const message of messages.value) {
    const date = new Date(message.createdAt)
    if (Number.isNaN(date.getTime())) continue
    const day = byDay.get(dayKey(date))
    if (!day) continue
    if (message.direction === 'inbound') day.inbound += 1
    else day.outbound += 1
  }
  const max = Math.max(1, ...days.map((day) => Math.max(day.inbound, day.outbound)))
  return days.map((day) => ({
    ...day,
    label: day.date.toLocaleDateString(undefined, { weekday: 'short' }),
    inHeight: day.inbound === 0 ? 3 : Math.max(6, Math.round((day.inbound / max) * 100)),
    outHeight: day.outbound === 0 ? 3 : Math.max(6, Math.round((day.outbound / max) * 100)),
  }))
})
const chartTotal = computed(() => chart.value.reduce((sum, day) => sum + day.inbound + day.outbound, 0))
const recentMessages = computed(() => messages.value.slice(0, 6))
const recentDevices = computed(() => devices.value.slice(0, 3))
const hasDevices = computed(() => devices.value.length > 0)

const setupSteps = computed(() => [
  { title: 'Account created', text: 'Your workspace is ready.', done: true },
  {
    title: 'Connect a phone',
    text: hasDevices.value ? 'Gateway paired and syncing.' : 'Pair the Android gateway.',
    done: hasDevices.value,
  },
  {
    title: 'Send your first message',
    text: messages.value.length ? 'Messages are flowing.' : 'Queue a test from Messages.',
    done: messages.value.length > 0,
  },
])
const setupCompleted = computed(() => setupSteps.value.filter((step) => step.done).length)
const setupProgress = computed(() => Math.round((setupCompleted.value / setupSteps.value.length) * 100))
const nextSetupLink = computed(() => (hasDevices.value ? '/messages' : '/onboarding'))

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
    lastUpdated.value = new Date()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load the dashboard.'
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

onMounted(async () => {
  await loadData()
  refreshTimer = window.setInterval(() => loadData(true), 20000)
})

onBeforeUnmount(() => {
  if (refreshTimer) window.clearInterval(refreshTimer)
})
</script>

<template>
  <WorkspaceShell
    title="Overview"
    eyebrow="Dashboard"
    description="A live view of your gateway, message volume, and delivery health."
  >
    <template #actions>
      <span v-if="lastUpdated" class="ui-live">
        <span class="ui-live-dot" />
        Live · {{ formatRelative(lastUpdated.toISOString()) }}
      </span>
      <button
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="refreshing"
        @click="loadData(true)"
      >
        <RefreshCw :size="15" :class="{ 'ui-spin': refreshing }" />
        {{ refreshing ? 'Refreshing' : 'Refresh' }}
      </button>
      <router-link class="ui-btn ui-btn--secondary" to="/onboarding">
        <Plus :size="15" />
        Connect phone
      </router-link>
      <router-link class="ui-btn ui-btn--primary" to="/messages">
        <Send :size="15" />
        Send message
      </router-link>
    </template>

    <div class="ui-content">
      <div v-if="error" class="ui-notice ui-notice--error">
        <TriangleAlert :size="17" />
        <span>{{ error }}</span>
      </div>

      <div v-if="loading" class="ui-stats">
        <article v-for="index in 4" :key="index" class="ui-stat">
          <div class="ui-stack" style="width: 70%">
            <UiSkeleton width="48%" height="11px" />
            <UiSkeleton width="72%" height="27px" />
            <UiSkeleton width="58%" height="10px" />
          </div>
        </article>
      </div>
      <div v-else class="ui-stats">
        <UiMetric
          label="Online gateways"
          :value="`${onlineDevices}/${devices.length}`"
          :hint="devices.length ? 'Phones reporting recently' : 'No phone connected yet'"
          :icon="Smartphone"
          tone="green"
        />
        <UiMetric
          label="Messages today"
          :value="todayMessages"
          hint="Across inbound and outbound"
          :icon="MessageSquare"
        />
        <UiMetric
          label="In the queue"
          :value="queuedMessages"
          hint="Waiting for a gateway"
          :icon="Clock3"
          tone="amber"
        />
        <UiMetric
          label="Delivery rate"
          :value="delivery === null ? '—' : `${delivery}%`"
          :hint="deliveryHint"
          :icon="CircleCheck"
          :tone="delivery !== null && delivery < 90 ? 'red' : 'violet'"
        />
      </div>

      <section v-if="!loading && !hasDevices" class="ui-banner">
        <div class="ui-banner-copy">
          <p class="ui-banner-eyebrow">Get started</p>
          <h2 class="ui-banner-title">Connect your first phone</h2>
          <p class="ui-banner-text">
            Pair the Android gateway with a QR code. One app, one pairing, then the
            web controls polling, SIM choice, and delivery.
          </p>
          <div class="ui-banner-actions">
            <router-link class="ui-btn ui-btn--light" to="/onboarding">Connect a phone</router-link>
            <a class="ui-btn ui-btn--ghost" style="color: #c5cede" :href="siteLink('/download/')" target="_blank" rel="noreferrer">
              Install guide
              <ArrowRight :size="14" />
            </a>
          </div>
          <div class="ui-banner-steps">
            <span class="ui-banner-step"><strong>1</strong> Install the app</span>
            <span class="ui-banner-step"><strong>2</strong> Scan the code</span>
            <span class="ui-banner-step"><strong>3</strong> Send a test</span>
          </div>
        </div>
        <div class="ui-banner-visual" aria-hidden="true">
          <QrCode :size="42" :stroke-width="1.4" />
        </div>
      </section>

      <div v-else-if="!loading && onlineDevices === 0" class="ui-notice ui-notice--warning">
        <TriangleAlert :size="17" />
        <span>
          All gateways are offline right now. Open TxtFlow Gateway on the phone and
          tap <strong>Check now</strong>.
        </span>
        <router-link class="ui-link" to="/devices">View devices</router-link>
      </div>

      <div class="ui-dashboard-grid">
        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Traffic</p>
              <h2 class="ui-card-title">Message volume</h2>
              <p class="ui-card-subtitle">Inbound and outbound over the last seven days.</p>
            </div>
            <div class="ui-chart-total">
              <strong>{{ chartTotal }}</strong>
              total
            </div>
          </div>
          <div class="ui-chart">
            <div class="ui-chart-head">
              <div class="ui-legend">
                <span class="ui-legend-item"><span class="ui-legend-dot" /> Inbound</span>
                <span class="ui-legend-item"><span class="ui-legend-dot ui-legend-dot--out" /> Outbound</span>
              </div>
              <span class="ui-faint" style="font-size: 10.5px">Last 7 days</span>
            </div>
            <div v-if="chartTotal === 0" class="ui-chart-empty">
              No messages in this period yet.<br />
              Connect a phone and send your first message.
            </div>
            <template v-else>
              <div class="ui-chart-bars">
                <div v-for="day in chart" :key="day.label" class="ui-bar-col">
                  <div class="ui-bar-stack">
                    <span
                      class="ui-bar is-in"
                      :style="{ height: `${day.inHeight}%` }"
                      :title="`${day.inbound} inbound`"
                    />
                    <span
                      class="ui-bar is-out"
                      :style="{ height: `${day.outHeight}%` }"
                      :title="`${day.outbound} outbound`"
                    />
                  </div>
                  <span class="ui-chart-label">{{ day.label }}</span>
                </div>
              </div>
            </template>
          </div>
        </section>

        <div class="ui-stack" style="gap: 18px">
        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Devices</p>
              <h2 class="ui-card-title">Gateway health</h2>
              <p class="ui-card-subtitle">The phones currently serving this workspace.</p>
            </div>
            <router-link class="ui-link" to="/devices">Manage</router-link>
          </div>
          <div class="ui-card-body">
            <UiEmpty
              v-if="!recentDevices.length"
              title="No gateway connected"
              text="Pair an Android phone to start sending and receiving SMS."
            >
              <template #icon><Smartphone :size="22" /></template>
              <template #actions>
                <router-link class="ui-btn ui-btn--primary ui-btn--sm" to="/onboarding">
                  Connect a phone
                </router-link>
              </template>
            </UiEmpty>
            <div v-else class="ui-device-list">
              <router-link
                v-for="device in recentDevices"
                :key="device.id"
                class="ui-device-row"
                to="/devices"
              >
                <span :class="['ui-device-avatar', device.active && 'is-online']">
                  <Smartphone :size="17" :stroke-width="1.8" />
                  <span :class="['ui-device-status', device.active && 'is-online']" />
                </span>
                <span class="ui-device-copy">
                  <span class="ui-device-name">{{ device.name }}</span>
                  <span class="ui-device-sub">{{ device.phoneNumber || 'Phone number unknown' }}</span>
                </span>
                <span class="ui-device-side">
                  <strong>{{ device.active ? 'Online' : 'Offline' }}</strong>
                  <span>{{ formatRelative(device.lastSeenAt) }}</span>
                </span>
              </router-link>
            </div>
          </div>
        </section>

        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Shortcuts</p>
              <h2 class="ui-card-title">Quick actions</h2>
            </div>
          </div>
          <div class="ui-card-body--flush">
            <router-link class="ui-action-row" to="/messages">
              <span class="ui-action-icon"><Send :size="16" /></span>
              <span class="ui-action-copy">
                <span class="ui-action-title">Send a message</span>
                <span class="ui-action-text">Compose for a contact or number.</span>
              </span>
              <ArrowRight class="ui-action-arrow" :size="15" />
            </router-link>
            <router-link class="ui-action-row" to="/onboarding">
              <span class="ui-action-icon"><Smartphone :size="16" /></span>
              <span class="ui-action-copy">
                <span class="ui-action-title">Connect a phone</span>
                <span class="ui-action-text">Pair another Android gateway.</span>
              </span>
              <ArrowRight class="ui-action-arrow" :size="15" />
            </router-link>
            <router-link class="ui-action-row" to="/api-keys">
              <span class="ui-action-icon"><KeyRound :size="16" /></span>
              <span class="ui-action-copy">
                <span class="ui-action-title">Create an API key</span>
                <span class="ui-action-text">Send from your own application.</span>
              </span>
              <ArrowRight class="ui-action-arrow" :size="15" />
            </router-link>
          </div>
        </section>
        </div>
      </div>

      <div class="ui-dashboard-grid">
        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Inbox</p>
              <h2 class="ui-card-title">Recent messages</h2>
              <p class="ui-card-subtitle">The latest traffic across all gateways.</p>
            </div>
            <router-link class="ui-link" to="/messages">View all</router-link>
          </div>
          <div v-if="loading" class="ui-loading-card">
            <UiSkeleton width="100%" height="42px" />
            <UiSkeleton width="100%" height="42px" />
            <UiSkeleton width="100%" height="42px" />
          </div>
          <div v-else-if="!recentMessages.length" class="ui-card-body">
            <UiEmpty
              title="No messages yet"
              text="Messages sent from the web or your API will appear here."
            >
              <template #icon><MessageSquare :size="22" /></template>
              <template #actions>
                <router-link class="ui-btn ui-btn--primary ui-btn--sm" to="/messages">
                  Send a message
                </router-link>
              </template>
            </UiEmpty>
          </div>
          <div v-else class="ui-message-list">
            <router-link
              v-for="message in recentMessages"
              :key="message.id"
              class="ui-message-row"
              to="/messages"
            >
              <span :class="['ui-message-icon', message.direction === 'outbound' && 'is-out']">
                <ArrowDownLeft v-if="message.direction === 'inbound'" :size="16" />
                <ArrowUpRight v-else :size="16" />
              </span>
              <span class="ui-message-main">
                <span class="ui-message-phone">
                  {{ message.phoneNumber }}
                  <UiStatus :status="message.status" />
                </span>
                <span class="ui-message-preview">{{ truncate(message.body, 100) }}</span>
                <span v-if="message.failureCode" class="ui-message-error">
                  {{ message.errorMessage || message.failureCode }}
                </span>
              </span>
              <span class="ui-message-time">{{ formatRelative(message.createdAt) }}</span>
            </router-link>
          </div>
        </section>

        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Getting started</p>
              <h2 class="ui-card-title">Setup checklist</h2>
              <p class="ui-card-subtitle">{{ setupCompleted }} of {{ setupSteps.length }} complete</p>
            </div>
            <span class="ui-faint" style="font-size: 10.5px">{{ setupProgress }}%</span>
          </div>
          <div class="ui-card-body">
            <div class="ui-progress" style="margin-bottom: 8px">
              <div class="ui-progress-bar" :style="{ width: `${setupProgress}%` }" />
            </div>
            <div class="ui-checklist">
              <div v-for="(step, index) in setupSteps" :key="step.title" class="ui-check-item">
                <span :class="['ui-check-icon', step.done && 'is-done']">
                  <Check v-if="step.done" :size="13" />
                  <template v-else>{{ index + 1 }}</template>
                </span>
                <span class="ui-check-copy">
                  <span class="ui-check-title">{{ step.title }}</span>
                  <span class="ui-check-text">{{ step.text }}</span>
                </span>
              </div>
            </div>
            <div v-if="setupCompleted < setupSteps.length" style="margin-top: 12px">
              <router-link class="ui-btn ui-btn--secondary ui-btn--sm" :to="nextSetupLink">
                Continue setup
                <ArrowRight :size="14" />
              </router-link>
            </div>
            <p v-else class="ui-notice ui-notice--success" style="margin-top: 12px">
              <CircleCheck :size="16" />
              You're all set. New traffic will appear here automatically.
            </p>
          </div>
        </section>
      </div>

    </div>
  </WorkspaceShell>
</template>
