<script setup lang="ts">
import {
  ChevronLeft,
  CircleAlert,
  MessageSquare,
  Plus,
  RefreshCw,
  RotateCcw,
  Search,
  Send,
  Smartphone,
  UserRound,
} from '@lucide/vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import UiStatus from '../components/ui/UiStatus.vue'
import { fetchDevices, type Device } from '../services/devices'
import { formatRelative } from '../services/display'
import {
  fetchContactDirectory,
  fetchThread,
  fetchThreads,
  retryMessage,
  sendMessage,
  type ContactDirectoryEntry,
  type Message,
  type MessageThread,
} from '../services/messages'

const route = useRoute()

const threads = ref<MessageThread[]>([])
const messages = ref<Message[]>([])
const devices = ref<Device[]>([])
const contacts = ref<ContactDirectoryEntry[]>([])
const selectedPhone = ref('')
const newMessage = ref(false)
const draftPhone = ref('')
const query = ref('')
const body = ref('')
const deviceId = ref('')
const loading = ref(true)
const refreshing = ref(false)
const loadingThread = ref(false)
const sending = ref(false)
const retryingId = ref('')
const error = ref('')
const notice = ref('')
const live = ref<Date | null>(null)
const conversationEl = ref<HTMLElement | null>(null)
const composerInput = ref<HTMLTextAreaElement | null>(null)
const phoneInput = ref<HTMLInputElement | null>(null)
const suggestionsOpen = ref(false)
let refreshTimer: number | undefined
let noticeTimer: number | undefined
let threadRequestId = 0

const activePhone = computed(() =>
  newMessage.value || !selectedPhone.value ? draftPhone.value : selectedPhone.value,
)
const activeThread = computed(
  () => threads.value.find((thread) => samePhone(thread.phoneNumber, activePhone.value)) || null,
)
const activeContact = computed(
  () => activeThread.value?.contactName || contactForPhone(activePhone.value)?.name || '',
)
const conversationTitle = computed(
  () => activeContact.value || activePhone.value || 'New message',
)
const conversationSubtitle = computed(() => {
  if (activeContact.value) return activePhone.value
  if (activePhone.value) return 'Not in the contact directory'
  return 'Choose a contact or enter a phone number'
})
const conversationOpen = computed(() => Boolean(selectedPhone.value || newMessage.value))
const onlineDevices = computed(() => devices.value.filter((device) => device.active).length)
const segments = computed(() => Math.max(1, Math.ceil(body.value.length / 160)))
const canSend = computed(
  () => activePhone.value.trim().length > 0 && body.value.trim().length > 0,
)
const filteredThreads = computed(() => {
  const term = query.value.trim().toLowerCase()
  if (!term) return threads.value
  return threads.value.filter((thread) => {
    return (
      (thread.contactName || '').toLowerCase().includes(term) ||
      thread.phoneNumber.toLowerCase().includes(term) ||
      thread.lastMessage.body.toLowerCase().includes(term)
    )
  })
})
const contactSuggestions = computed(() => {
  if (!newMessage.value) return []
  const term = draftPhone.value.trim().toLowerCase()
  if (!term) return []
  const digits = phoneKey(term)
  return contacts.value
    .filter((contact) => {
      if (contact.name.toLowerCase().includes(term)) return true
      if (contact.phoneNumber.toLowerCase().includes(term)) return true
      return digits ? phoneKey(contact.phoneNumber).includes(digits) : false
    })
    .slice(0, 6)
})
const showSuggestions = computed(
  () =>
    newMessage.value &&
    suggestionsOpen.value &&
    contactSuggestions.value.length > 0 &&
    draftPhone.value.trim().length > 0,
)

function phoneKey(value: string) {
  const digits = value.replace(/\D/g, '')
  return digits.length > 10 ? digits.slice(-10) : digits
}

function samePhone(left: string, right: string) {
  const key = phoneKey(left)
  return Boolean(key) && key === phoneKey(right)
}

function contactForPhone(phone: string) {
  return contacts.value.find((contact) => samePhone(contact.phoneNumber, phone)) || null
}

function threadName(thread: MessageThread) {
  return thread.contactName || thread.phoneNumber
}

function needsReply(thread: MessageThread) {
  if (!thread.lastInboundAt) return false
  if (!thread.lastOutboundAt) return true
  return new Date(thread.lastInboundAt).getTime() > new Date(thread.lastOutboundAt).getTime()
}

function initials(label: string) {
  const trimmed = label.trim()
  if (!trimmed) return '?'
  if (/^[+\d\s().-]+$/.test(trimmed)) {
    return trimmed.replace(/\D/g, '').slice(-2) || '?'
  }
  const parts = trimmed.split(/\s+/).slice(0, 2)
  return parts.map((part) => part.charAt(0)).join('').toUpperCase()
}

function toneClass(label: string) {
  let total = 0
  for (const character of label) total += character.charCodeAt(0)
  return `is-tone-${total % 6}`
}

function formatMessageTime(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    hour: 'numeric',
    minute: '2-digit',
  }).format(new Date(value))
}

function dayLabel(value: string) {
  const date = new Date(value)
  const today = new Date()
  const yesterday = new Date()
  yesterday.setDate(today.getDate() - 1)
  if (date.toDateString() === today.toDateString()) return 'Today'
  if (date.toDateString() === yesterday.toDateString()) return 'Yesterday'
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: date.getFullYear() === today.getFullYear() ? undefined : 'numeric',
  }).format(date)
}

function showDay(message: Message, index: number) {
  if (index === 0) return true
  return (
    new Date(message.occurredAt).toDateString() !==
    new Date(messages.value[index - 1].occurredAt).toDateString()
  )
}

function isNearBottom() {
  const element = conversationEl.value
  if (!element) return true
  return element.scrollHeight - element.scrollTop - element.clientHeight < 140
}

function showNotice(message: string) {
  notice.value = message
  if (noticeTimer) window.clearTimeout(noticeTimer)
  noticeTimer = window.setTimeout(() => {
    notice.value = ''
  }, 4200)
}

async function scrollToBottom(force = true) {
  await nextTick()
  const element = conversationEl.value
  if (!element) return
  if (force || isNearBottom()) {
    element.scrollTop = element.scrollHeight
  }
}

async function loadThread(phone: string, forceScroll = true) {
  const requestId = ++threadRequestId
  loadingThread.value = true
  const nearBottom = isNearBottom()
  try {
    const nextMessages = await fetchThread(phone)
    if (requestId !== threadRequestId) return
    messages.value = nextMessages
    if (forceScroll || nearBottom) await scrollToBottom(forceScroll)
  } catch (threadError) {
    if (requestId === threadRequestId) {
      error.value =
        threadError instanceof Error ? threadError.message : 'Unable to load the conversation.'
    }
  } finally {
    if (requestId === threadRequestId) loadingThread.value = false
  }
}

async function selectThread(thread: MessageThread, forceScroll = true) {
  selectedPhone.value = thread.phoneNumber
  newMessage.value = false
  draftPhone.value = thread.phoneNumber
  suggestionsOpen.value = false
  await loadThread(thread.phoneNumber, forceScroll)
}

async function openPhone(phone: string) {
  const match = threads.value.find((thread) => samePhone(thread.phoneNumber, phone))
  if (match) {
    await selectThread(match)
    return
  }
  selectedPhone.value = phone
  newMessage.value = false
  draftPhone.value = phone
  suggestionsOpen.value = false
  messages.value = []
  await loadThread(phone)
}

async function startNewMessage() {
  selectedPhone.value = ''
  newMessage.value = true
  draftPhone.value = ''
  messages.value = []
  body.value = ''
  suggestionsOpen.value = false
  error.value = ''
  notice.value = ''
  await nextTick()
  phoneInput.value?.focus()
}

function backToList() {
  selectedPhone.value = ''
  newMessage.value = false
  draftPhone.value = ''
  messages.value = []
  body.value = ''
  suggestionsOpen.value = false
}

function chooseContact(contact: ContactDirectoryEntry) {
  draftPhone.value = contact.phoneNumber
  suggestionsOpen.value = false
  phoneInput.value?.focus()
}

async function loadContacts() {
  try {
    contacts.value = await fetchContactDirectory()
  } catch {
    contacts.value = []
  }
}

async function refreshData(silent = true) {
  if (refreshing.value) return
  refreshing.value = true
  const nearBottom = isNearBottom()
  try {
    const [nextThreads, nextDevices] = await Promise.all([fetchThreads(100), fetchDevices()])
    threads.value = nextThreads
    devices.value = nextDevices
    if (!deviceId.value && nextDevices.length) {
      deviceId.value = nextDevices[0].id
    }
    if (selectedPhone.value) {
      const match = nextThreads.find((thread) =>
        samePhone(thread.phoneNumber, selectedPhone.value),
      )
      if (match) selectedPhone.value = match.phoneNumber
      const phoneAtStart = selectedPhone.value
      const nextMessages = await fetchThread(phoneAtStart)
      if (selectedPhone.value !== phoneAtStart || loadingThread.value) return
      const changed =
        nextMessages.length !== messages.value.length ||
        nextMessages.at(-1)?.id !== messages.value.at(-1)?.id
      messages.value = nextMessages
      if (changed && nearBottom) await scrollToBottom()
    }
    live.value = new Date()
  } catch (refreshError) {
    if (!silent) {
      error.value =
        refreshError instanceof Error ? refreshError.message : 'Unable to refresh messages.'
    }
  } finally {
    refreshing.value = false
  }
}

async function loadInitial() {
  loading.value = true
  error.value = ''
  try {
    const [threadsResult, devicesResult, contactsResult] = await Promise.allSettled([
      fetchThreads(100),
      fetchDevices(),
      fetchContactDirectory(),
    ])
    if (threadsResult.status === 'rejected') throw threadsResult.reason
    if (devicesResult.status === 'rejected') throw devicesResult.reason

    threads.value = threadsResult.value
    devices.value = devicesResult.value
    contacts.value = contactsResult.status === 'fulfilled' ? contactsResult.value : []
    if (!deviceId.value && devices.value.length) {
      deviceId.value = devices.value[0].id
    }

    const target = typeof route.query.to === 'string' ? route.query.to.trim() : ''
    const narrow = window.matchMedia('(max-width: 760px)').matches
    if (target) {
      await openPhone(target)
    } else if (threads.value.length && !narrow) {
      await selectThread(threads.value[0])
    }
    live.value = new Date()
  } catch (loadError) {
    error.value = loadError instanceof Error ? loadError.message : 'Unable to load messages.'
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!canSend.value || sending.value) return
  const phone = activePhone.value.trim()
  sending.value = true
  error.value = ''
  notice.value = ''
  try {
    const message = await sendMessage({
      phoneNumber: phone,
      body: body.value,
      deviceId: deviceId.value || null,
    })
    body.value = ''
    selectedPhone.value = message.phoneNumber
    newMessage.value = false
    draftPhone.value = message.phoneNumber
    suggestionsOpen.value = false
    showNotice(`Queued ${message.id.slice(0, 8)}. It will send when a gateway claims it.`)

    try {
      const nextThreads = await fetchThreads(100)
      threads.value = nextThreads
      await loadThread(message.phoneNumber)
      live.value = new Date()
    } catch {
      error.value = 'Message queued, but the conversation could not refresh.'
    }
  } catch (sendError) {
    error.value = sendError instanceof Error ? sendError.message : 'Unable to queue the message.'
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
    showNotice(`Queued retry ${queued.id.slice(0, 8)}.`)
    await refreshData(true)
  } catch (retryError) {
    error.value = retryError instanceof Error ? retryError.message : 'Unable to retry the message.'
  } finally {
    retryingId.value = ''
  }
}

function insertVariable(token: string) {
  const input = composerInput.value
  if (!input) {
    body.value += token
    return
  }
  const start = input.selectionStart ?? body.value.length
  const end = input.selectionEnd ?? start
  body.value = body.value.slice(0, start) + token + body.value.slice(end)
  void nextTick(() => {
    input.focus()
    const cursor = start + token.length
    input.setSelectionRange(cursor, cursor)
  })
}

function onComposerKeydown(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
    event.preventDefault()
    void submit()
  }
}

function onWindowFocus() {
  if (document.visibilityState !== 'visible') return
  void loadContacts()
  void refreshData(true)
}

watch(
  () => route.query.to,
  (value) => {
    if (typeof value === 'string' && value.trim() && !loading.value) {
      void openPhone(value.trim())
    }
  },
)

onMounted(async () => {
  window.addEventListener('focus', onWindowFocus)
  document.addEventListener('visibilitychange', onWindowFocus)
  await loadInitial()
  refreshTimer = window.setInterval(() => refreshData(true), 15000)
})

onBeforeUnmount(() => {
  window.removeEventListener('focus', onWindowFocus)
  document.removeEventListener('visibilitychange', onWindowFocus)
  if (refreshTimer) window.clearInterval(refreshTimer)
  if (noticeTimer) window.clearTimeout(noticeTimer)
})
</script>

<template>
  <WorkspaceShell
    title="Messages"
    eyebrow="Inbox"
    description="Threaded conversations with contact names, delivery status, and replies from your own SIM."
  >
    <template #actions>
      <span v-if="live" class="ui-live">
        <span class="ui-live-dot" />
        Live · {{ formatRelative(live.toISOString()) }}
      </span>
      <button
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="refreshing"
        @click="refreshData(false)"
      >
        <RefreshCw :size="15" :class="{ 'ui-spin': refreshing }" />
        {{ refreshing ? 'Refreshing' : 'Refresh' }}
      </button>
    </template>

    <div class="ui-content">
      <div v-if="error" class="ui-notice ui-notice--error">
        <CircleAlert :size="17" />
        <span>{{ error }}</span>
      </div>

      <div v-if="loading" class="ui-thread-layout">
        <aside class="ui-thread-list-card">
          <div class="ui-loading-card" style="padding: 20px">
            <UiSkeleton width="60%" height="18px" />
            <UiSkeleton width="100%" height="38px" />
            <UiSkeleton width="100%" height="58px" />
            <UiSkeleton width="100%" height="58px" />
            <UiSkeleton width="100%" height="58px" />
          </div>
        </aside>
        <section class="ui-thread-panel">
          <div class="ui-loading-card" style="padding: 28px">
            <UiSkeleton width="42%" height="22px" />
            <UiSkeleton width="100%" height="80px" />
            <UiSkeleton width="82%" height="50px" />
            <UiSkeleton width="100%" height="54px" />
            <UiSkeleton width="100%" height="120px" />
          </div>
        </section>
      </div>

      <div v-else class="ui-thread-layout" :class="{ 'is-conversation': conversationOpen }">
        <aside class="ui-thread-list-card">
          <header class="ui-thread-list-head">
            <div>
              <p class="ui-card-kicker">Conversations</p>
              <h2 class="ui-thread-list-title">
                {{ threads.length }} thread{{ threads.length === 1 ? '' : 's' }}
              </h2>
            </div>
            <button class="ui-btn ui-btn--primary ui-btn--sm" type="button" @click="startNewMessage">
              <Plus :size="14" />
              New
            </button>
          </header>

          <label class="ui-search ui-thread-search">
            <Search :size="15" />
            <input
              v-model="query"
              class="ui-input"
              type="search"
              placeholder="Search conversations"
            />
          </label>

          <div v-if="!threads.length" class="ui-thread-list-empty">
            <UiEmpty
              title="No conversations yet"
              text="Start a message to open your first thread. Contacts in the address book appear by name."
            >
              <template #icon><MessageSquare :size="22" /></template>
              <template #actions>
                <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" @click="startNewMessage">
                  New message
                </button>
              </template>
            </UiEmpty>
          </div>

          <div v-else-if="!filteredThreads.length" class="ui-thread-list-empty">
            <UiEmpty
              title="No matches"
              text="Try a name, number, or a word from the latest message."
            >
              <template #icon><Search :size="22" /></template>
            </UiEmpty>
          </div>

          <nav v-else class="ui-thread-list" aria-label="Conversations">
            <button
              v-for="thread in filteredThreads"
              :key="thread.phoneNumber"
              class="ui-thread-item"
              :class="{ 'is-active': samePhone(thread.phoneNumber, activePhone) }"
              type="button"
              @click="selectThread(thread)"
            >
              <span
                class="ui-thread-avatar"
                :class="toneClass(threadName(thread))"
                aria-hidden="true"
              >
                {{ initials(threadName(thread)) }}
              </span>
              <span class="ui-thread-item-copy">
                <span class="ui-thread-item-top">
                  <span class="ui-thread-item-name">{{ threadName(thread) }}</span>
                  <span class="ui-thread-item-time">
                    {{ formatRelative(thread.lastMessage.occurredAt) }}
                  </span>
                </span>
                <span class="ui-thread-item-preview">
                  <span v-if="thread.lastMessage.direction === 'outbound'">You: </span>
                  {{ thread.lastMessage.body }}
                </span>
                <span v-if="thread.contactName" class="ui-thread-item-phone">
                  {{ thread.phoneNumber }}
                </span>
              </span>
              <span v-if="needsReply(thread)" class="ui-thread-reply-dot" title="Waiting for a reply" />
            </button>
          </nav>
        </aside>

        <section class="ui-thread-panel">
          <template v-if="conversationOpen">
            <header class="ui-thread-panel-head">
              <button
                class="ui-thread-back"
                type="button"
                aria-label="Back to conversations"
                @click="backToList"
              >
                <ChevronLeft :size="18" />
              </button>
              <span
                class="ui-thread-avatar"
                :class="toneClass(conversationTitle)"
                aria-hidden="true"
              >
                {{ initials(conversationTitle) }}
              </span>
              <div class="ui-thread-panel-copy">
                <h2 class="ui-thread-panel-title">{{ conversationTitle }}</h2>
                <p class="ui-thread-panel-sub">{{ conversationSubtitle }}</p>
              </div>
              <span v-if="activeContact" class="ui-chip ui-chip--violet">
                <UserRound :size="12" />
                Contact
              </span>
              <span v-if="onlineDevices" class="ui-chip ui-chip--success">
                {{ onlineDevices }} gateway{{ onlineDevices === 1 ? '' : 's' }} online
              </span>
            </header>

            <div ref="conversationEl" class="ui-thread-messages">
              <div v-if="loadingThread" class="ui-thread-message-loading">
                <UiSkeleton width="42%" height="42px" />
                <UiSkeleton width="54%" height="58px" />
                <UiSkeleton width="36%" height="42px" />
              </div>

              <div v-else-if="!messages.length" class="ui-thread-start">
                <span class="ui-thread-start-icon"><MessageSquare :size="22" /></span>
                <h3>No messages yet</h3>
                <p>
                  {{
                    activePhone
                      ? 'Send the first message below to start this conversation.'
                      : 'Choose a contact or enter a phone number to start a new thread.'
                  }}
                </p>
              </div>

              <template v-else>
                <template v-for="(message, index) in messages" :key="message.id">
                  <p v-if="showDay(message, index)" class="ui-thread-day">
                    {{ dayLabel(message.occurredAt) }}
                  </p>
                  <article
                    class="ui-thread-bubble-row"
                    :class="message.direction === 'outbound' ? 'is-outbound' : 'is-inbound'"
                  >
                    <div class="ui-thread-bubble">
                      <p class="ui-thread-bubble-body">{{ message.body }}</p>
                      <div class="ui-thread-bubble-meta">
                        <span>{{ formatMessageTime(message.occurredAt) }}</span>
                        <UiStatus
                          v-if="message.direction === 'outbound'"
                          :status="message.status"
                        />
                        <span v-if="message.deviceName" class="ui-thread-device">
                          {{ message.deviceName }}
                        </span>
                      </div>
                      <p v-if="message.failureCode" class="ui-thread-bubble-error">
                        {{ message.errorMessage || message.failureCode }}
                      </p>
                      <button
                        v-if="message.direction === 'outbound' && message.status === 'failed'"
                        class="ui-btn ui-btn--secondary ui-btn--sm ui-thread-retry"
                        type="button"
                        :disabled="retryingId === message.id"
                        @click="retry(message)"
                      >
                        <RotateCcw :size="13" />
                        {{ retryingId === message.id ? 'Retrying…' : 'Retry' }}
                      </button>
                    </div>
                  </article>
                </template>
              </template>
            </div>

            <form class="ui-thread-composer" @submit.prevent="submit">
              <div v-if="newMessage" class="ui-thread-to">
                <label class="ui-label" for="message-to">To</label>
                <div class="ui-thread-to-input">
                  <input
                    id="message-to"
                    ref="phoneInput"
                    v-model="draftPhone"
                    class="ui-input"
                    type="tel"
                    inputmode="tel"
                    autocomplete="off"
                    placeholder="+639171234567 or a contact name"
                    @focus="suggestionsOpen = true"
                    @input="suggestionsOpen = true"
                  />
                  <div v-if="showSuggestions" class="ui-thread-suggestions">
                    <button
                      v-for="contact in contactSuggestions"
                      :key="contact.id"
                      class="ui-thread-suggestion"
                      type="button"
                      @mousedown.prevent="chooseContact(contact)"
                    >
                      <span
                        class="ui-thread-avatar is-small"
                        :class="toneClass(contact.name)"
                        aria-hidden="true"
                      >
                        {{ initials(contact.name) }}
                      </span>
                      <span>
                        <strong>{{ contact.name }}</strong>
                        <span>{{ contact.phoneNumber }}</span>
                      </span>
                    </button>
                  </div>
                </div>
                <p v-if="!contacts.length" class="ui-help">
                  No contact directory is installed. You can still enter a phone number.
                </p>
              </div>
              <div v-else class="ui-thread-to-static">
                <span class="ui-label">To</span>
                <strong>{{ conversationTitle }}</strong>
                <span v-if="activeContact" class="ui-faint">{{ activePhone }}</span>
              </div>

              <div class="ui-thread-composer-main">
                <label class="ui-thread-gateway">
                  <Smartphone :size="14" />
                  <select v-model="deviceId" class="ui-select">
                    <option value="">Any available gateway</option>
                    <option v-for="device in devices" :key="device.id" :value="device.id">
                      {{ device.name }}{{ device.active ? ' · online' : ' · idle' }}
                    </option>
                  </select>
                </label>
                <div class="ui-thread-composer-input">
                  <textarea
                    ref="composerInput"
                    v-model="body"
                    class="ui-textarea"
                    rows="2"
                    maxlength="4096"
                    placeholder="Write a reply…"
                    aria-label="Message"
                    @keydown="onComposerKeydown"
                  />
                  <button
                    class="ui-btn ui-btn--primary ui-thread-send"
                    type="submit"
                    :disabled="sending || !canSend"
                    aria-label="Send message"
                  >
                    <span v-if="sending" class="ui-spinner" />
                    <Send v-else :size="16" />
                  </button>
                </div>
              </div>
              <div class="ui-variable-row" aria-label="Message variables">
                <span>Insert variable</span>
                <button
                  v-for="variable in [
                    'client_name',
                    'client_phone',
                    'clinic_name',
                    'appointment_date',
                    'appointment_time',
                    'doctor_name',
                  ]"
                  :key="variable"
                  class="ui-variable-chip"
                  type="button"
                  @click="insertVariable(`{{ ${variable} }}`)"
                >
                  {{ variable }}
                </button>
              </div>
              <div class="ui-thread-composer-foot">
                <span>
                  {{
                    devices.length
                      ? `${onlineDevices} of ${devices.length} gateway${devices.length === 1 ? '' : 's'} online.`
                      : 'Messages stay queued until a phone is paired.'
                  }}
                </span>
                <span :class="['ui-counter', body.length > 160 && 'is-over']">
                  {{ body.length }}/160 · {{ segments }} segment{{ segments === 1 ? '' : 's' }}
                </span>
              </div>
            </form>
          </template>

          <div v-else class="ui-thread-panel-empty">
            <UiEmpty
              title="Select a conversation"
              text="Choose a thread on the left or start a new message. Replies and delivery status stay in one place."
            >
              <template #icon><MessageSquare :size="22" /></template>
              <template #actions>
                <button class="ui-btn ui-btn--primary" type="button" @click="startNewMessage">
                  New message
                </button>
              </template>
            </UiEmpty>
          </div>
        </section>
      </div>
    </div>

    <div v-if="notice" class="ui-thread-toast" role="status">
      {{ notice }}
    </div>
  </WorkspaceShell>
</template>
