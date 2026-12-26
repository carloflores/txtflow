<script setup lang="ts">
import { CircleAlert, Pencil, RefreshCw } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { ApiError } from '../services/api'
import { handlePluginRequest } from '../services/pluginBridge'
import { instanceState } from '../services/instance'
import { ensurePlugins, pluginState } from '../services/pluginState'
import { setPluginEnabled } from '../services/plugins'
import { sessionState } from '../services/session'

const route = useRoute()
const router = useRouter()

const frame = ref<HTMLIFrameElement | null>(null)
const frameReady = ref(false)
const frameStalled = ref(false)
const reloadToken = ref(0)
const enabling = ref(false)
const error = ref('')
let stallTimer: number | undefined
const pluginId = computed(() => String(route.params.pluginId || ''))
const plugin = computed(() => pluginState.plugins.find((item) => item.id === pluginId.value) || null)
const canManage = computed(() =>
  ['owner', 'admin'].includes(sessionState.workspace?.role || ''),
)

const activePage = computed(() => {
  const page = typeof route.params.page === 'string' ? route.params.page : ''
  if (page) return page
  return plugin.value?.navigation[0]?.page || ''
})

const frameKey = computed(
  () => `${plugin.value?.id || 'missing'}:${plugin.value?.updatedAt || ''}:${reloadToken.value}`,
)

const frameSrc = computed(() => {
  if (!plugin.value) return ''
  const entry = plugin.value.ui?.entry || 'ui/index.html'
  const path = entry
    .split('/')
    .filter(Boolean)
    .map((part) => encodeURIComponent(part))
    .join('/')
  return `/api/plugins/${encodeURIComponent(plugin.value.id)}/assets/${path}?v=${encodeURIComponent(
    plugin.value.updatedAt,
  )}`
})

function cssValue(name: string, fallback: string) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return value || fallback
}

function themeTokens() {
  return {
    bg: cssValue('--ui-bg', '#f5f6f8'),
    surface: cssValue('--ui-surface', '#ffffff'),
    surfaceSoft: cssValue('--ui-surface-soft', '#fafbfc'),
    ink: cssValue('--ui-ink', '#0b0d12'),
    muted: cssValue('--ui-muted', '#667085'),
    faint: cssValue('--ui-faint', '#98a2b3'),
    border: cssValue('--ui-border', '#e6e9ef'),
    borderStrong: cssValue('--ui-border-strong', '#d5dae3'),
    accent: cssValue('--ui-accent', '#2f6bff'),
    accentSoft: cssValue('--ui-accent-soft', '#eef3ff'),
    green: cssValue('--ui-green', '#12b76a'),
    greenSoft: cssValue('--ui-green-soft', '#e9f9f0'),
    amber: cssValue('--ui-amber', '#f79009'),
    amberSoft: cssValue('--ui-amber-soft', '#fff6e8'),
    red: cssValue('--ui-red', '#f04438'),
    redSoft: cssValue('--ui-red-soft', '#fff0ee'),
    violet: cssValue('--ui-violet', '#7a5af8'),
    violetSoft: cssValue('--ui-violet-soft', '#f2efff'),
    radius: cssValue('--ui-radius', '18px'),
    radiusSm: cssValue('--ui-radius-sm', '12px'),
    font:
      'Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  }
}

function postToFrame(message: Record<string, unknown>) {
  frame.value?.contentWindow?.postMessage(message, '*')
}

function sendInit() {
  if (!plugin.value) return
  const payload = {
    plugin: {
      id: plugin.value.id,
      name: plugin.value.name,
      version: plugin.value.version,
      description: plugin.value.description,
      author: plugin.value.author,
      icon: plugin.value.icon,
      permissions: plugin.value.permissions,
      navigation: plugin.value.navigation,
      collections: plugin.value.collections,
      ui: plugin.value.ui,
    },
    workspace: sessionState.workspace
      ? {
          id: sessionState.workspace.id,
          name: sessionState.workspace.name,
          role: sessionState.workspace.role,
        }
      : null,
    user: sessionState.user
      ? {
          id: sessionState.user.id,
          name: sessionState.user.name,
          email: sessionState.user.email,
        }
      : null,
    instance: {
      name: instanceState.name,
      version: instanceState.version,
    },
    theme: themeTokens(),
    page: activePage.value,
  }
  // Vue state is reactive; postMessage only accepts structured-cloneable data.
  postToFrame(JSON.parse(JSON.stringify({ type: 'txtflow:init', payload })))
  frameReady.value = true
  frameStalled.value = false
  if (stallTimer) {
    window.clearTimeout(stallTimer)
    stallTimer = undefined
  }
}

function navigate(page: string) {
  if (!plugin.value) return
  const base = `/plugins/${encodeURIComponent(plugin.value.id)}`
  void router.replace(page ? `${base}/${encodeURIComponent(page)}` : base)
}

function openMessages(phoneNumber: string) {
  void router.push({ path: '/messages', query: { to: phoneNumber } })
}

async function handleRequest(data: Record<string, unknown>) {
  const id = typeof data.id === 'string' ? data.id.slice(0, 64) : ''
  const method = typeof data.method === 'string' ? data.method : ''
  if (!id || !method || !plugin.value) return

  try {
    const result = await handlePluginRequest(plugin.value, method, data.params, {
      navigate,
      openMessages,
    })
    postToFrame({ type: 'txtflow:response', id, ok: true, result })
  } catch (requestError) {
    const apiError = requestError instanceof ApiError ? requestError : null
    postToFrame({
      type: 'txtflow:response',
      id,
      ok: false,
      error: {
        code: apiError?.code || 'plugin_error',
        message:
          requestError instanceof Error ? requestError.message : 'The plugin request failed.',
        status: apiError?.status || 500,
      },
    })
  }
}

function onMessage(event: MessageEvent) {
  if (!frame.value || event.source !== frame.value.contentWindow) return
  const data = event.data
  if (!data || typeof data !== 'object' || Array.isArray(data)) return

  if (data.type === 'txtflow:ready') {
    sendInit()
    return
  }
  if (data.type === 'txtflow:request') {
    void handleRequest(data as Record<string, unknown>)
  }
}

function beginFrameLoad() {
  frameReady.value = false
  frameStalled.value = false
  if (stallTimer) window.clearTimeout(stallTimer)
  stallTimer = window.setTimeout(() => {
    if (!frameReady.value) frameStalled.value = true
  }, 12000)
}

function reload() {
  beginFrameLoad()
  reloadToken.value += 1
}

async function enablePlugin() {
  if (!plugin.value) return
  enabling.value = true
  error.value = ''
  try {
    await setPluginEnabled(plugin.value.id, true)
    await ensurePlugins(true)
  } catch (enableError) {
    if (enableError instanceof ApiError && enableError.status === 404) {
      await ensurePlugins(true)
      return
    }
    error.value =
      enableError instanceof Error ? enableError.message : 'Could not enable the plugin.'
  } finally {
    enabling.value = false
  }
}

watch(activePage, (page) => {
  if (frameReady.value) {
    postToFrame({ type: 'txtflow:navigate', page })
  }
})

watch(
  [plugin, () => route.params.page],
  () => {
    const current = plugin.value
    const rawPage = typeof route.params.page === 'string' ? route.params.page : ''
    if (!current || !rawPage) return
    if (!current.navigation.some((item) => item.page === rawPage)) {
      void router.replace(`/plugins/${encodeURIComponent(current.id)}`)
    }
  },
  { immediate: true },
)

watch(frameKey, () => {
  beginFrameLoad()
})

onMounted(async () => {
  window.addEventListener('message', onMessage)
  beginFrameLoad()
  await ensurePlugins(true)
})

onBeforeUnmount(() => {
  window.removeEventListener('message', onMessage)
  if (stallTimer) window.clearTimeout(stallTimer)
})
</script>

<template>
  <WorkspaceShell
    :title="plugin?.name || 'Plugin'"
    eyebrow="Extension"
    :description="plugin?.description || 'A plugin adds its own screens and data to this workspace.'"
  >
    <template #actions>
      <router-link
        v-if="canManage && plugin"
        class="ui-btn ui-btn--secondary"
        :to="`/plugins/studio/${plugin.id}`"
      >
        <Pencil :size="15" />
        Edit plugin
      </router-link>
      <button
        v-if="plugin"
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="!plugin.enabled"
        @click="reload"
      >
        <RefreshCw :size="15" />
        Reload
      </button>
    </template>

    <div class="ui-content">
      <div v-if="error" class="ui-notice ui-notice--error">
        <CircleAlert :size="17" />
        <span>{{ error }}</span>
      </div>

      <div v-if="pluginState.error" class="ui-notice ui-notice--error">
        <CircleAlert :size="17" />
        <span>{{ pluginState.error }}</span>
      </div>

      <div v-if="!pluginState.ready" class="ui-card ui-plugin-state">
        <UiSkeleton width="100%" height="48px" />
        <UiSkeleton width="70%" height="16px" />
        <UiSkeleton width="100%" height="300px" />
      </div>

      <div v-else-if="!plugin" class="ui-card ui-plugin-state">
        <UiEmpty
          title="Plugin not available"
          text="This plugin is not installed on the instance, or its id changed. Open the plugin store to install it."
        >
          <template #actions>
            <router-link class="ui-btn ui-btn--primary" to="/plugins">
              Open plugins
            </router-link>
          </template>
        </UiEmpty>
      </div>

      <div v-else-if="!plugin.enabled" class="ui-card ui-plugin-state">
        <UiEmpty
          title="This plugin is disabled"
          text="Its screens are hidden and its data is not reachable. Re-enable it to use the plugin again."
        >
          <template #actions>
            <button
              v-if="canManage"
              class="ui-btn ui-btn--primary"
              type="button"
              :disabled="enabling"
              @click="enablePlugin"
            >
              {{ enabling ? 'Enabling…' : 'Enable plugin' }}
            </button>
            <router-link v-else class="ui-btn ui-btn--secondary" to="/plugins">
              View plugins
            </router-link>
          </template>
        </UiEmpty>
      </div>

      <div v-else class="ui-plugin-frame-card">
        <div v-if="!frameReady" class="ui-plugin-frame-loading">
          <template v-if="frameStalled">
            <span>The plugin did not start. Check its entry file in the studio.</span>
            <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" @click="reload">
              Try again
            </button>
          </template>
          <template v-else>
            <span class="ui-spinner" />
            <span>Starting {{ plugin.name }}…</span>
          </template>
        </div>
        <iframe
          ref="frame"
          :key="frameKey"
          :src="frameSrc"
          :title="`${plugin.name} plugin`"
          sandbox="allow-scripts allow-forms"
          referrerpolicy="no-referrer"
          class="ui-plugin-frame"
        />
      </div>
    </div>
  </WorkspaceShell>
</template>
