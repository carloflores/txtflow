<script setup lang="ts">
import {
  CircleAlert,
  Download,
  Pencil,
  Plus,
  RefreshCw,
  ShieldCheck,
  Store,
  Trash2,
  Upload,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiModal from '../components/ui/UiModal.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { ApiError } from '../services/api'
import { formatDate } from '../services/display'
import { pluginIcon } from '../services/pluginIcons'
import { ensurePlugins, pluginState } from '../services/pluginState'
import {
  downloadPluginBundle,
  fetchPluginStore,
  importPluginBundle,
  installPlugin,
  permissionDescription,
  setPluginEnabled,
  sourceLabel,
  uninstallPlugin,
  updatePlugin,
  type Plugin,
  type PluginManifest,
  type PluginStoreEntry,
} from '../services/plugins'
import { sessionState } from '../services/session'

type Tab = 'installed' | 'store'

const router = useRouter()
const tab = ref<Tab>('installed')
const store = ref<PluginStoreEntry[]>([])
const loadingStore = ref(true)
const refreshing = ref(false)
const error = ref('')
const notice = ref('')
const installTarget = ref<PluginStoreEntry | null>(null)
const installing = ref(false)
const uninstallTarget = ref<Plugin | null>(null)
const uninstalling = ref(false)
const toggling = ref('')
const updating = ref('')
const modalError = ref('')
const fileInput = ref<HTMLInputElement | null>(null)
const importing = ref(false)

const canManage = computed(() =>
  ['owner', 'admin'].includes(sessionState.workspace?.role || ''),
)
const installed = computed(() =>
  pluginState.plugins
    .slice()
    .sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' })),
)

function isNotFound(reason: unknown) {
  return reason instanceof ApiError && reason.status === 404
}

function isConflict(reason: unknown) {
  return reason instanceof ApiError && reason.status === 409
}

async function loadStore() {
  loadingStore.value = true
  try {
    store.value = await fetchPluginStore()
  } catch (storeError) {
    error.value =
      storeError instanceof Error ? storeError.message : 'Unable to load the plugin store.'
  } finally {
    loadingStore.value = false
  }
}

async function refresh() {
  if (refreshing.value) return
  refreshing.value = true
  error.value = ''
  try {
    await Promise.all([ensurePlugins(true), loadStore()])
  } finally {
    refreshing.value = false
  }
}

function openPlugin(plugin: Plugin) {
  void router.push(`/plugins/${plugin.id}`)
}

function openStudio(plugin?: Plugin) {
  void router.push(plugin ? `/plugins/studio/${plugin.id}` : '/plugins/studio')
}

function askInstall(entry: PluginStoreEntry) {
  if (!canManage.value) return
  modalError.value = ''
  installTarget.value = entry
}

async function confirmInstall() {
  if (!installTarget.value) return
  installing.value = true
  modalError.value = ''
  try {
    const installedPlugin = await installPlugin(installTarget.value.id)
    installTarget.value = null
    notice.value = `${installedPlugin.name} installed. Its screens are now in the sidebar.`
    await Promise.all([ensurePlugins(true), loadStore()])
    tab.value = 'installed'
  } catch (installError) {
    if (isConflict(installError)) {
      installTarget.value = null
      notice.value = 'That plugin is already installed.'
      await Promise.all([ensurePlugins(true), loadStore()])
      return
    }
    modalError.value =
      installError instanceof Error ? installError.message : 'Unable to install the plugin.'
  } finally {
    installing.value = false
  }
}

async function togglePlugin(plugin: Plugin) {
  if (toggling.value) return
  error.value = ''
  toggling.value = plugin.id
  try {
    const updated = await setPluginEnabled(plugin.id, !plugin.enabled)
    notice.value = `${updated.name} ${updated.enabled ? 'enabled' : 'disabled'}.`
    await ensurePlugins(true)
  } catch (toggleError) {
    if (isNotFound(toggleError)) {
      notice.value = `${plugin.name} is no longer installed.`
      await Promise.all([ensurePlugins(true), loadStore()])
      return
    }
    error.value =
      toggleError instanceof Error ? toggleError.message : 'Unable to update the plugin.'
  } finally {
    toggling.value = ''
  }
}

async function updateOfficial(entry: PluginStoreEntry) {
  if (updating.value) return
  error.value = ''
  updating.value = entry.id
  try {
    const updated = await updatePlugin(entry.id)
    notice.value = `${updated.name} updated to ${updated.version}. Existing records were kept.`
    await Promise.all([ensurePlugins(true), loadStore()])
  } catch (updateError) {
    if (isNotFound(updateError)) {
      notice.value = `${entry.name} is no longer installed.`
      await Promise.all([ensurePlugins(true), loadStore()])
      return
    }
    error.value =
      updateError instanceof Error ? updateError.message : 'Unable to update the plugin.'
  } finally {
    updating.value = ''
  }
}

async function confirmUninstall() {
  const plugin = uninstallTarget.value
  if (!plugin) return
  uninstalling.value = true
  modalError.value = ''
  try {
    await uninstallPlugin(plugin.id)
    uninstallTarget.value = null
    notice.value = `${plugin.name} uninstalled. Its data was deleted from every workspace.`
    await Promise.all([ensurePlugins(true), loadStore()])
  } catch (uninstallError) {
    if (isNotFound(uninstallError)) {
      uninstallTarget.value = null
      notice.value = `${plugin.name} was already removed.`
      await Promise.all([ensurePlugins(true), loadStore()])
      return
    }
    modalError.value =
      uninstallError instanceof Error ? uninstallError.message : 'Unable to uninstall the plugin.'
  } finally {
    uninstalling.value = false
  }
}

async function askUninstall(plugin: Plugin) {
  modalError.value = ''
  uninstallTarget.value = plugin
  try {
    await ensurePlugins(true)
    if (!pluginState.plugins.some((item) => item.id === plugin.id)) {
      uninstallTarget.value = null
      notice.value = `${plugin.name} was already removed.`
      await loadStore()
    }
  } catch {
    // Keep the dialog open; the confirm request will surface the real error.
  }
}

async function exportPlugin(plugin: Plugin) {
  error.value = ''
  try {
    await downloadPluginBundle(plugin.id)
    notice.value = `${plugin.name} exported. Share the JSON bundle to let someone else install it.`
  } catch (exportError) {
    error.value =
      exportError instanceof Error ? exportError.message : 'Unable to export the plugin.'
  }
}

function openImport() {
  fileInput.value?.click()
}

async function onImportFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  importing.value = true
  error.value = ''
  try {
    const parsed = JSON.parse(await file.text()) as {
      manifest?: unknown
      files?: unknown
    }
    if (!parsed || typeof parsed !== 'object' || !parsed.manifest || !parsed.files) {
      throw new Error('That file is not a TxtFlow plugin bundle.')
    }
    const plugin = await importPluginBundle({
      manifest: parsed.manifest as PluginManifest,
      files: parsed.files as Record<string, string>,
      enabled: true,
    })
    notice.value = `${plugin.name} imported and enabled.`
    await Promise.all([ensurePlugins(true), loadStore()])
    tab.value = 'installed'
  } catch (importError) {
    error.value =
      importError instanceof Error ? importError.message : 'Unable to import the plugin.'
  } finally {
    importing.value = false
    input.value = ''
  }
}

function reconcileOnFocus() {
  if (document.visibilityState !== 'visible') return
  if (refreshing.value || loadingStore.value) return
  if (installTarget.value || uninstallTarget.value) return
  void refresh()
}

onMounted(async () => {
  window.addEventListener('focus', reconcileOnFocus)
  document.addEventListener('visibilitychange', reconcileOnFocus)
  await ensurePlugins(true)
  if (!pluginState.plugins.length) tab.value = 'store'
  await loadStore()
})

onBeforeUnmount(() => {
  window.removeEventListener('focus', reconcileOnFocus)
  document.removeEventListener('visibilitychange', reconcileOnFocus)
})
</script>

<template>
  <WorkspaceShell
    title="Plugins"
    eyebrow="Extensions"
    description="Install official extensions or build your own. Plugins add screens, workspace-scoped data, and permission-gated access to messaging."
  >
    <template #actions>
      <input
        ref="fileInput"
        class="ui-plugin-hidden-input"
        type="file"
        accept=".json,application/json"
        @change="onImportFile"
      />
      <button
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="refreshing"
        @click="refresh"
      >
        <RefreshCw :size="15" :class="{ 'ui-spin': refreshing }" />
        {{ refreshing ? 'Refreshing' : 'Refresh' }}
      </button>
      <button
        v-if="canManage"
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="importing"
        @click="openImport"
      >
        <Upload :size="15" />
        {{ importing ? 'Importing…' : 'Import bundle' }}
      </button>
      <button
        v-if="canManage"
        class="ui-btn ui-btn--primary"
        type="button"
        @click="openStudio()"
      >
        <Plus :size="15" />
        Create plugin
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
      <div v-if="notice" class="ui-notice ui-notice--success">
        <span>{{ notice }}</span>
      </div>

      <div class="ui-plugin-tabs">
        <div class="ui-segmented" role="tablist" aria-label="Plugin views">
          <button
            class="ui-segment"
            :class="{ 'is-active': tab === 'installed' }"
            type="button"
            role="tab"
            :aria-selected="tab === 'installed'"
            @click="tab = 'installed'"
          >
            Installed ({{ installed.length }})
          </button>
          <button
            class="ui-segment"
            :class="{ 'is-active': tab === 'store' }"
            type="button"
            role="tab"
            :aria-selected="tab === 'store'"
            @click="tab = 'store'"
          >
            Store ({{ store.length }})
          </button>
        </div>
        <span class="ui-faint">
          Plugins are sandboxed and only reach the data and capabilities you approve.
        </span>
      </div>

      <template v-if="tab === 'installed'">
        <div v-if="!pluginState.ready" class="ui-card ui-plugin-state">
          <UiSkeleton width="100%" height="42px" />
          <UiSkeleton width="100%" height="42px" />
        </div>

        <div v-else-if="!installed.length" class="ui-card">
          <UiEmpty
            title="No plugins installed"
            text="Install Contacts & Groups from the store, or build a plugin in the browser and keep it private."
          >
            <template #icon><Store :size="22" /></template>
            <template #actions>
              <button class="ui-btn ui-btn--primary" type="button" @click="tab = 'store'">
                Browse the store
              </button>
              <button
                v-if="canManage"
                class="ui-btn ui-btn--secondary"
                type="button"
                @click="openStudio()"
              >
                Create a plugin
              </button>
            </template>
          </UiEmpty>
        </div>

        <div v-else class="ui-plugin-list">
          <article v-for="plugin in installed" :key="plugin.id" class="ui-plugin-card">
            <div class="ui-plugin-card-head">
              <span class="ui-plugin-icon">
                <component :is="pluginIcon(plugin.icon)" :size="20" :stroke-width="1.8" />
              </span>
              <div class="ui-plugin-copy">
                <div class="ui-plugin-name">
                  {{ plugin.name }}
                  <span class="ui-chip ui-chip--neutral">{{ plugin.version }}</span>
                  <span class="ui-chip" :class="plugin.enabled ? 'ui-chip--success' : 'ui-chip--warning'">
                    {{ plugin.enabled ? 'Enabled' : 'Disabled' }}
                  </span>
                </div>
                <p class="ui-plugin-desc">{{ plugin.description || 'No description.' }}</p>
                <p class="ui-plugin-meta">
                  {{ plugin.author || 'Unknown author' }} · {{ sourceLabel(plugin.source) }} ·
                  {{ plugin.collections.length }} collection{{ plugin.collections.length === 1 ? '' : 's' }} ·
                  installed {{ formatDate(plugin.installedAt) }}
                </p>
              </div>
            </div>

            <div class="ui-plugin-perms">
              <span v-for="permission in plugin.permissions" :key="permission" class="ui-chip ui-chip--info">
                {{ permission }}
              </span>
              <span v-if="!plugin.permissions.length" class="ui-chip ui-chip--neutral">
                No host permissions
              </span>
            </div>

            <div class="ui-plugin-card-foot">
              <button
                class="ui-plugin-toggle"
                :class="{ 'is-on': plugin.enabled }"
                type="button"
                role="switch"
                :aria-checked="plugin.enabled"
                :disabled="!canManage || toggling === plugin.id"
                @click="togglePlugin(plugin)"
              >
                <span class="ui-plugin-toggle-knob" />
                {{ plugin.enabled ? 'On' : 'Off' }}
              </button>
              <div class="ui-plugin-actions">
                <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" @click="openPlugin(plugin)">
                  Open
                </button>
                <button
                  v-if="canManage"
                  class="ui-icon-btn"
                  type="button"
                  title="Edit in studio"
                  aria-label="Edit in studio"
                  @click="openStudio(plugin)"
                >
                  <Pencil :size="15" />
                </button>
                <button
                  v-if="canManage"
                  class="ui-icon-btn"
                  type="button"
                  title="Export bundle"
                  aria-label="Export bundle"
                  @click="exportPlugin(plugin)"
                >
                  <Download :size="15" />
                </button>
                <button
                  v-if="canManage"
                  class="ui-icon-btn"
                  type="button"
                  title="Uninstall plugin"
                  aria-label="Uninstall plugin"
                  @click="askUninstall(plugin)"
                >
                  <Trash2 :size="15" />
                </button>
              </div>
            </div>
          </article>
        </div>

        <section v-if="canManage" class="ui-card ui-plugin-dev">
          <div>
            <p class="ui-card-kicker">Build</p>
            <h2 class="ui-card-title">Make a plugin in the browser</h2>
            <p class="ui-card-subtitle">
              A plugin is a JSON manifest plus a small HTML/JS app. Define collections, declare
              host permissions, and preview it before sharing the exported bundle.
            </p>
            <div class="ui-row" style="margin-top: 12px">
              <button class="ui-btn ui-btn--primary" type="button" @click="openStudio()">
                Open plugin studio
              </button>
              <button class="ui-btn ui-btn--secondary" type="button" @click="openImport">
                Import a bundle
              </button>
            </div>
          </div>
          <div class="ui-plugin-dev-list">
            <div><ShieldCheck :size="15" /> Sandboxed UI with a postMessage SDK</div>
            <div><ShieldCheck :size="15" /> Workspace-scoped record storage</div>
            <div><ShieldCheck :size="15" /> Explicit permissions for messaging</div>
          </div>
        </section>
      </template>

      <template v-else>
        <div v-if="loadingStore" class="ui-plugin-grid">
          <div class="ui-card ui-plugin-state">
            <UiSkeleton width="60%" height="18px" />
            <UiSkeleton width="100%" height="14px" />
            <UiSkeleton width="100%" height="42px" />
          </div>
        </div>

        <div v-else-if="!store.length" class="ui-card">
          <UiEmpty
            title="The store is empty"
            text="There are no bundled plugins on this instance yet. You can still build one or import a shared bundle."
          >
            <template #icon><Store :size="22" /></template>
            <template #actions>
              <button v-if="canManage" class="ui-btn ui-btn--primary" type="button" @click="openStudio()">
                Create a plugin
              </button>
            </template>
          </UiEmpty>
        </div>

        <div v-else class="ui-plugin-grid">
          <article v-for="entry in store" :key="entry.id" class="ui-plugin-card">
            <div class="ui-plugin-card-head">
              <span class="ui-plugin-icon">
                <component :is="pluginIcon(entry.icon)" :size="20" :stroke-width="1.8" />
              </span>
              <div class="ui-plugin-copy">
                <div class="ui-plugin-name">
                  {{ entry.name }}
                  <span class="ui-chip ui-chip--violet">Official</span>
                  <span class="ui-chip ui-chip--neutral">{{ entry.version }}</span>
                </div>
                <p class="ui-plugin-desc">{{ entry.description }}</p>
                <p class="ui-plugin-meta">by {{ entry.author || 'Unknown author' }}</p>
              </div>
            </div>

            <div class="ui-plugin-perms">
              <span v-for="permission in entry.permissions" :key="permission" class="ui-chip ui-chip--info">
                {{ permission }}
              </span>
              <span v-if="!entry.permissions.length" class="ui-chip ui-chip--neutral">
                No host permissions
              </span>
            </div>

            <div class="ui-plugin-card-foot">
              <span v-if="entry.installed && entry.updateAvailable" class="ui-chip ui-chip--warning">
                Update available
              </span>
              <span v-else-if="entry.installed" class="ui-chip ui-chip--success">
                Installed{{ entry.installedVersion ? ` ${entry.installedVersion}` : '' }}
              </span>
              <span v-else class="ui-faint">Adds a workspace extension</span>
              <div class="ui-plugin-actions">
                <button
                  v-if="entry.installed && entry.updateAvailable"
                  class="ui-btn ui-btn--primary ui-btn--sm"
                  type="button"
                  :disabled="!canManage || updating === entry.id"
                  @click="updateOfficial(entry)"
                >
                  <RefreshCw :size="13" />
                  {{ updating === entry.id ? 'Updating…' : `Update to ${entry.version}` }}
                </button>
                <button
                  v-else-if="entry.installed"
                  class="ui-btn ui-btn--secondary ui-btn--sm"
                  type="button"
                  @click="router.push(`/plugins/${entry.id}`)"
                >
                  Open
                </button>
                <button
                  v-else
                  class="ui-btn ui-btn--primary ui-btn--sm"
                  type="button"
                  :disabled="!canManage"
                  @click="askInstall(entry)"
                >
                  Install
                </button>
              </div>
            </div>
          </article>

          <article class="ui-plugin-card is-dev">
            <div class="ui-plugin-card-head">
              <span class="ui-plugin-icon is-violet"><Plus :size="20" /></span>
              <div class="ui-plugin-copy">
                <div class="ui-plugin-name">Your next plugin</div>
                <p class="ui-plugin-desc">
                  Start from a commented template in the studio. Edit the manifest and UI, preview
                  it live, then export the bundle to share.
                </p>
              </div>
            </div>
            <div class="ui-plugin-perms">
              <span class="ui-chip ui-chip--neutral">Manifest</span>
              <span class="ui-chip ui-chip--neutral">Sandboxed UI</span>
              <span class="ui-chip ui-chip--neutral">Records API</span>
            </div>
            <div class="ui-plugin-card-foot">
              <span class="ui-faint">Build privately or share</span>
              <div class="ui-plugin-actions">
                <button
                  class="ui-btn ui-btn--secondary ui-btn--sm"
                  type="button"
                  :disabled="!canManage"
                  @click="openStudio()"
                >
                  Open studio
                </button>
              </div>
            </div>
          </article>
        </div>
      </template>
    </div>

    <UiModal
      :open="installTarget !== null"
      title="Install plugin"
      subtitle="Review what this plugin can reach before you install it."
      @close="installTarget = null"
    >
      <div v-if="modalError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ modalError }}</span>
      </div>
      <div class="ui-plugin-install-head">
        <span class="ui-plugin-icon">
          <component :is="pluginIcon(installTarget?.icon)" :size="20" :stroke-width="1.8" />
        </span>
        <div>
          <p class="ui-plugin-install-name">{{ installTarget?.name }}</p>
          <p class="ui-faint">{{ installTarget?.description }}</p>
        </div>
      </div>
      <div class="ui-plugin-perm-list">
        <div v-for="permission in installTarget?.permissions || []" :key="permission" class="ui-plugin-perm">
          <ShieldCheck :size="16" />
          <div>
            <strong>{{ permission }}</strong>
            <span>{{ permissionDescription(permission) }}</span>
          </div>
        </div>
        <p v-if="!(installTarget?.permissions || []).length" class="ui-help">
          This plugin does not access messaging or gateways. It only manages its own records.
        </p>
      </div>
      <div class="ui-notice ui-notice--info">
        <CircleAlert :size="16" />
        <span>
          Plugin UI runs in a sandbox. All data is scoped to this workspace, and the plugin only
          gets the permissions listed above.
        </span>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="installTarget = null">
          Cancel
        </button>
        <button
          class="ui-btn ui-btn--primary"
          type="button"
          :disabled="installing"
          @click="confirmInstall"
        >
          {{ installing ? 'Installing…' : 'Install plugin' }}
        </button>
      </template>
    </UiModal>

    <UiModal
      :open="uninstallTarget !== null"
      title="Uninstall plugin?"
      subtitle="The plugin is removed for this instance and its workspace data is deleted."
      @close="uninstallTarget = null"
    >
      <div v-if="modalError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ modalError }}</span>
      </div>
      <div class="ui-notice ui-notice--warning">
        <CircleAlert :size="16" />
        <span>
          <strong>{{ uninstallTarget?.name }}</strong> will stop appearing in the sidebar. Every
          workspace's records for this plugin will be deleted. This cannot be undone.
        </span>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="uninstallTarget = null">
          Cancel
        </button>
        <button
          class="ui-btn ui-btn--danger"
          type="button"
          :disabled="uninstalling"
          @click="confirmUninstall"
        >
          {{ uninstalling ? 'Uninstalling…' : 'Uninstall plugin' }}
        </button>
      </template>
    </UiModal>
  </WorkspaceShell>
</template>
