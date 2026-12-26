<script setup lang="ts">
import {
  Check,
  CircleAlert,
  Clipboard,
  KeyRound,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
} from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import { siteLink } from '../config'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiModal from '../components/ui/UiModal.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import {
  createApiKey,
  fetchApiKeys,
  revokeApiKey,
  type ApiKey,
  type CreatedApiKey,
} from '../services/apiKeys'
import { formatDate, formatRelative } from '../services/display'

const keys = ref<ApiKey[]>([])
const loading = ref(true)
const refreshing = ref(false)
const error = ref('')
const notice = ref('')
const createOpen = ref(false)
const creating = ref(false)
const createdKey = ref<CreatedApiKey | null>(null)
const revokeTarget = ref<ApiKey | null>(null)
const revoking = ref(false)
const modalError = ref('')
const name = ref('')
const copied = ref('')
let copyTimer: number | undefined

const activeKeys = computed(() => keys.value.filter((key) => !key.revokedAt).length)

async function loadKeys(silent = false) {
  if (refreshing.value) return
  if (!silent) loading.value = true
  refreshing.value = true
  error.value = ''
  try {
    keys.value = await fetchApiKeys()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load API keys.'
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

function openCreate() {
  name.value = ''
  modalError.value = ''
  createOpen.value = true
}

async function submitCreate() {
  creating.value = true
  modalError.value = ''
  try {
    const created = await createApiKey(name.value)
    createOpen.value = false
    createdKey.value = created
    await loadKeys(true)
  } catch (err) {
    modalError.value = err instanceof Error ? err.message : 'Unable to create the key.'
  } finally {
    creating.value = false
  }
}

async function copyValue(value: string, label: string) {
  await navigator.clipboard.writeText(value)
  copied.value = label
  if (copyTimer) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copied.value = ''
  }, 2200)
}

function askRevoke(key: ApiKey) {
  modalError.value = ''
  revokeTarget.value = key
}

async function confirmRevoke() {
  const key = revokeTarget.value
  if (!key) return
  revoking.value = true
  modalError.value = ''
  try {
    await revokeApiKey(key.id)
    revokeTarget.value = null
    notice.value = `${key.name} revoked. Any integration using it will stop working.`
    await loadKeys(true)
  } catch (err) {
    modalError.value = err instanceof Error ? err.message : 'Unable to revoke the key.'
  } finally {
    revoking.value = false
  }
}

onMounted(loadKeys)
</script>

<template>
  <WorkspaceShell
    title="API keys"
    eyebrow="Developers"
    description="Give your own code a workspace-scoped key for sending and reading messages."
  >
    <template #actions>
      <button class="ui-btn ui-btn--secondary" type="button" :disabled="refreshing" @click="loadKeys(true)">
        <RefreshCw :size="15" :class="{ 'ui-spin': refreshing }" />
        {{ refreshing ? 'Refreshing' : 'Refresh' }}
      </button>
      <button class="ui-btn ui-btn--primary" type="button" @click="openCreate">
        <Plus :size="15" />
        Create API key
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

      <div class="ui-keys-layout">
        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">Access</p>
              <h2 class="ui-card-title">Workspace keys</h2>
              <p class="ui-card-subtitle">
                {{ activeKeys }} active key{{ activeKeys === 1 ? '' : 's' }} for this workspace.
              </p>
            </div>
            <span class="ui-chip ui-chip--neutral">{{ keys.length }} total</span>
          </div>

          <div v-if="loading" class="ui-loading-card">
            <UiSkeleton width="100%" height="54px" />
            <UiSkeleton width="100%" height="54px" />
          </div>

          <div v-else-if="!keys.length" class="ui-card-body">
            <UiEmpty
              title="No API keys yet"
              text="Create a key to send SMS from your own application, script, or backend."
            >
              <template #icon><KeyRound :size="22" /></template>
              <template #actions>
                <button class="ui-btn ui-btn--primary" type="button" @click="openCreate">
                  Create your first key
                </button>
              </template>
            </UiEmpty>
          </div>

          <div v-else class="ui-key-list">
            <article v-for="key in keys" :key="key.id" class="ui-key-row">
              <div class="ui-key-main">
                <div class="ui-key-name">
                  <span class="ui-stat-icon" style="width: 30px; height: 30px; border-radius: 9px">
                    <KeyRound :size="15" />
                  </span>
                  {{ key.name }}
                  <span v-if="key.revokedAt" class="ui-chip ui-chip--neutral">Revoked</span>
                </div>
                <code class="ui-key-code">{{ key.prefix }}…{{ key.lastFour }}</code>
                <div class="ui-key-scopes">
                  <span v-for="scope in key.scopes" :key="scope" class="ui-chip ui-chip--info">
                    {{ scope }}
                  </span>
                </div>
              </div>
              <div class="ui-key-side">
                <div class="ui-key-side-text">
                  Last used
                  <strong>{{ formatRelative(key.lastUsedAt) }}</strong>
                  <span class="ui-faint">Created {{ formatDate(key.createdAt) }}</span>
                </div>
                <button
                  v-if="!key.revokedAt"
                  class="ui-icon-btn"
                  type="button"
                  aria-label="Revoke key"
                  title="Revoke key"
                  @click="askRevoke(key)"
                >
                  <Trash2 :size="15" />
                </button>
              </div>
            </article>
          </div>
        </section>

        <aside class="ui-stack" style="gap: 16px">
          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Quick start</p>
                <h2 class="ui-card-title">Send from code</h2>
                <p class="ui-card-subtitle">POST a message with a bearer key.</p>
              </div>
              <span class="ui-stat-icon is-violet"><Clipboard :size="17" /></span>
            </div>
            <div class="ui-card-body">
              <pre class="ui-code"><code>curl -X POST \
  https://your-domain.example/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: order-1042" \
  -d '{
    "to": "+639171234567",
    "body": "Your order is ready."
  }'</code></pre>
              <div class="ui-row" style="margin-top: 10px">
                <button
                  class="ui-btn ui-btn--secondary ui-btn--sm"
                  type="button"
                  @click="copyValue('curl -X POST https://your-domain.example/v1/messages', 'curl')"
                >
                  <Clipboard :size="13" />
                  {{ copied === 'curl' ? 'Copied' : 'Copy endpoint' }}
                </button>
                <a class="ui-link" :href="siteLink('/docs/api/')" target="_blank" rel="noreferrer">
                  API docs
                </a>
              </div>
            </div>
          </section>

          <section class="ui-card">
            <div class="ui-card-header">
              <div>
                <p class="ui-card-kicker">Safety</p>
                <h2 class="ui-card-title">Treat keys like passwords</h2>
                <p class="ui-card-subtitle">The full value is shown only once.</p>
              </div>
              <span class="ui-stat-icon is-green"><ShieldCheck :size="17" /></span>
            </div>
            <div class="ui-card-body">
              <div class="ui-checklist">
                <div class="ui-check-item">
                  <span class="ui-check-icon is-done"><Check :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Stored hashed</span>
                    <span class="ui-check-text">The server never stores the raw key.</span>
                  </span>
                </div>
                <div class="ui-check-item">
                  <span class="ui-check-icon is-done"><Check :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Revoke immediately</span>
                    <span class="ui-check-text">Compromised keys stop working instantly.</span>
                  </span>
                </div>
                <div class="ui-check-item">
                  <span class="ui-check-icon is-done"><Check :size="13" /></span>
                  <span class="ui-check-copy">
                    <span class="ui-check-title">Workspace scoped</span>
                    <span class="ui-check-text">A key only reaches this workspace.</span>
                  </span>
                </div>
              </div>
            </div>
          </section>
        </aside>
      </div>
    </div>

    <UiModal
      :open="createOpen"
      title="Create API key"
      subtitle="Give the key a name that tells you where it is used."
      @close="createOpen = false"
    >
      <div v-if="modalError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ modalError }}</span>
      </div>
      <label class="ui-field">
        <span class="ui-label">Label</span>
        <input
          v-model="name"
          class="ui-input"
          type="text"
          maxlength="120"
          placeholder="Production server"
          @keyup.enter="submitCreate"
        />
      </label>
      <p class="ui-help">
        The key is shown once after creation. Copy it into your password manager or
        deployment secrets before closing the next dialog.
      </p>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="createOpen = false">Cancel</button>
        <button class="ui-btn ui-btn--primary" type="button" :disabled="creating || !name.trim()" @click="submitCreate">
          <span v-if="creating" class="ui-spinner ui-spinner--dark" />
          {{ creating ? 'Creating...' : 'Create key' }}
        </button>
      </template>
    </UiModal>

    <UiModal
      :open="createdKey !== null"
      title="API key created"
      subtitle="Copy it now. It will not be shown again."
      @close="createdKey = null"
    >
      <div class="ui-key-reveal">
        <p class="ui-key-reveal-title">{{ createdKey?.name }}</p>
        <code class="ui-key-value">{{ createdKey?.key }}</code>
        <div class="ui-key-reveal-actions">
          <button
            class="ui-btn ui-btn--light ui-btn--sm"
            type="button"
            @click="copyValue(createdKey?.key || '', 'key')"
          >
            <Clipboard :size="13" />
            {{ copied === 'key' ? 'Copied' : 'Copy key' }}
          </button>
        </div>
      </div>
      <div class="ui-notice ui-notice--warning">
        <CircleAlert :size="16" />
        <span>Store this key somewhere safe before closing this dialog.</span>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--primary" type="button" @click="createdKey = null">
          I saved the key
        </button>
      </template>
    </UiModal>

    <UiModal
      :open="revokeTarget !== null"
      title="Revoke this key?"
      subtitle="Any integration using it will stop working immediately."
      @close="revokeTarget = null"
    >
      <div v-if="modalError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ modalError }}</span>
      </div>
      <div class="ui-notice ui-notice--warning">
        <CircleAlert :size="16" />
        <span>
          <strong>{{ revokeTarget?.name }}</strong> will be disabled. This cannot be undone.
        </span>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="revokeTarget = null">Cancel</button>
        <button class="ui-btn ui-btn--danger" type="button" :disabled="revoking" @click="confirmRevoke">
          <span v-if="revoking" class="ui-spinner" />
          {{ revoking ? 'Revoking...' : 'Revoke key' }}
        </button>
      </template>
    </UiModal>
  </WorkspaceShell>
</template>
