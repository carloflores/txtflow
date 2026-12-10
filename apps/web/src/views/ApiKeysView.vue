<script setup lang="ts">
import { onMounted, ref } from 'vue'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import {
  createApiKey,
  fetchApiKeys,
  revokeApiKey,
  type ApiKey,
  type CreatedApiKey,
} from '../services/apiKeys'
import { formatRelative } from '../services/display'

const keys = ref<ApiKey[]>([])
const loading = ref(true)
const creating = ref(false)
const revokingId = ref('')
const name = ref('')
const error = ref('')
const notice = ref('')
const createdKey = ref<CreatedApiKey | null>(null)

async function loadKeys() {
  error.value = ''
  try {
    keys.value = await fetchApiKeys()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to load API keys.'
  } finally {
    loading.value = false
  }
}

async function submit() {
  error.value = ''
  notice.value = ''
  creating.value = true
  try {
    createdKey.value = await createApiKey(name.value)
    name.value = ''
    await loadKeys()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to create the key.'
  } finally {
    creating.value = false
  }
}

async function copyKey() {
  if (!createdKey.value) return
  await navigator.clipboard.writeText(createdKey.value.key)
  notice.value = 'API key copied.'
}

async function revoke(key: ApiKey) {
  if (!window.confirm(`Revoke ${key.name}? Any integration using it will stop working.`)) {
    return
  }
  revokingId.value = key.id
  error.value = ''
  notice.value = ''
  try {
    await revokeApiKey(key.id)
    notice.value = `${key.name} revoked.`
    await loadKeys()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to revoke the key.'
  } finally {
    revokingId.value = ''
  }
}

onMounted(loadKeys)
</script>

<template>
  <WorkspaceShell
    title="API keys"
    description="Give your own code a workspace-scoped key for sending and reading messages."
  >
    <template #header-actions>
      <button class="crm-button crm-button-secondary" type="button" :disabled="loading" @click="loadKeys">
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
    </template>

    <template #aside>
      <div class="crm-panel-section">
        <p class="crm-section-kicker">Create</p>
        <h2 class="crm-section-title">New API key</h2>
        <form class="crm-form" @submit.prevent="submit">
          <label>
            <span>Label</span>
            <input v-model="name" type="text" placeholder="Production server" />
          </label>
          <button class="crm-button" type="submit" :disabled="creating">
            {{ creating ? 'Creating...' : 'Create key' }}
          </button>
        </form>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Safety</p>
        <h2 class="crm-section-title">Treat keys like passwords</h2>
        <p class="crm-copy-muted">
          Keys are stored hashed. The full value is shown once. Revoke a key immediately
          if it leaks.
        </p>
      </div>

      <div class="crm-panel-section">
        <p class="crm-section-kicker">Help</p>
        <h2 class="crm-section-title">API docs</h2>
        <p class="crm-copy-muted">
          The public API uses bearer keys, idempotency keys, and the same delivery
          pipeline as the dashboard.
        </p>
        <router-link class="crm-button crm-button-secondary" to="/docs">Open docs</router-link>
      </div>
    </template>

    <div class="crm-page-stack">
      <p v-if="error" class="crm-inline-error">{{ error }}</p>
      <p v-if="notice" class="feedback success">{{ notice }}</p>

      <div v-if="createdKey" class="key-reveal">
        <strong>Copy this key now. It will not be shown again.</strong>
        <code>{{ createdKey.key }}</code>
        <div class="crm-form-actions">
          <button class="crm-button" type="button" @click="copyKey">Copy key</button>
          <button class="crm-button crm-button-secondary" type="button" @click="createdKey = null">
            I saved it
          </button>
        </div>
      </div>

      <div v-if="loading" class="crm-card">
        <p class="crm-empty">Loading API keys...</p>
      </div>

      <div v-else-if="!keys.length" class="crm-card">
        <p class="crm-empty">No API keys yet. Create one to send from code.</p>
      </div>

      <div v-else class="stack-md">
        <article v-for="key in keys" :key="key.id" class="crm-card">
          <div class="row-between">
            <div>
              <p class="crm-section-kicker">API key</p>
              <h2 class="crm-section-title">{{ key.name }}</h2>
              <p class="crm-copy-muted">
                <code>{{ key.prefix }}…{{ key.lastFour }}</code> ·
                {{ key.scopes.join(', ') }}
              </p>
            </div>
            <div class="crm-form-actions">
              <span class="muted">Last used {{ formatRelative(key.lastUsedAt) }}</span>
              <button
                class="crm-button crm-button-secondary"
                type="button"
                :disabled="revokingId === key.id"
                @click="revoke(key)"
              >
                {{ revokingId === key.id ? 'Revoking...' : 'Revoke' }}
              </button>
            </div>
          </div>
        </article>
      </div>

      <section class="crm-card">
        <div class="crm-card-head">
          <div>
            <p class="crm-section-kicker">Quick start</p>
            <h2 class="crm-section-title">Send an SMS from code</h2>
          </div>
          <router-link class="crm-text-link" to="/docs">API docs</router-link>
        </div>
        <pre class="code-block"><code>curl -X POST https://your-domain.example/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: order-1042" \
  -d '{
    "to": "+639171234567",
    "body": "Your order is ready."
  }'</code></pre>
        <p class="crm-copy-muted">
          The response includes the message ID and status. Reuse the idempotency key to
          retry a request without creating a duplicate.
        </p>
      </section>
    </div>
  </WorkspaceShell>
</template>
