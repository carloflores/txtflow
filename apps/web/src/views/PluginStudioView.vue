<script setup lang="ts">
import {
  ArrowLeft,
  CircleAlert,
  FilePlus2,
  Play,
  RefreshCw,
  Save,
  Trash2,
} from '@lucide/vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'

import WorkspaceShell from '../components/WorkspaceShell.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiModal from '../components/ui/UiModal.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { siteLink } from '../config'
import { pluginIcon } from '../services/pluginIcons'
import { ensurePlugins, pluginState } from '../services/pluginState'
import {
  createPluginBundle,
  fetchPluginBundle,
  savePluginBundle,
  setPluginEnabled,
  type Plugin,
  type PluginBundle,
  type PluginManifest,
} from '../services/plugins'
import { sessionState } from '../services/session'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const loadError = ref('')
const manifestText = ref('')
const files = ref<Record<string, string>>({})
const selectedFile = ref('plugin.json')
const dirty = ref(false)
const saving = ref(false)
const error = ref('')
const notice = ref('')
const addOpen = ref(false)
const newFilePath = ref('')
const addError = ref('')
const deleteTarget = ref<string | null>(null)
const toggling = ref(false)

const newId = ref('')
const newName = ref('My plugin')
const newDescription = ref('')
const creating = ref(false)
const createError = ref('')

const pluginId = computed(() => (typeof route.params.id === 'string' ? route.params.id : ''))
const plugin = computed<Plugin | null>(
  () => pluginState.plugins.find((item) => item.id === pluginId.value) || null,
)
const canManage = computed(() =>
  ['owner', 'admin'].includes(sessionState.workspace?.role || ''),
)
const manifestName = computed(() => {
  try {
    const parsed = JSON.parse(manifestText.value) as PluginManifest
    return parsed.name || pluginId.value
  } catch {
    return pluginId.value
  }
})
const manifestIcon = computed(() => {
  try {
    const parsed = JSON.parse(manifestText.value) as PluginManifest
    return parsed.icon || 'sparkles'
  } catch {
    return 'sparkles'
  }
})
const fileList = computed(() => ['plugin.json', ...Object.keys(files.value).sort()])
const selectedContent = computed(() =>
  selectedFile.value === 'plugin.json'
    ? manifestText.value
    : files.value[selectedFile.value] ?? '',
)
const isEntryFile = computed(() => {
  try {
    const parsed = JSON.parse(manifestText.value) as PluginManifest
    return parsed.ui?.entry === selectedFile.value
  } catch {
    return false
  }
})

function markDirty() {
  dirty.value = true
  notice.value = ''
}

function updateContent(value: string) {
  if (selectedFile.value === 'plugin.json') {
    manifestText.value = value
  } else {
    files.value = { ...files.value, [selectedFile.value]: value }
  }
  markDirty()
}

function selectFile(path: string) {
  selectedFile.value = path
}

function onEditorInput(event: Event) {
  const target = event.target as HTMLTextAreaElement | null
  if (target) updateContent(target.value)
}

async function loadBundle() {
  if (!pluginId.value || !canManage.value) return
  loading.value = true
  loadError.value = ''
  error.value = ''
  try {
    const bundle: PluginBundle = await fetchPluginBundle(pluginId.value)
    manifestText.value = JSON.stringify(bundle.manifest, null, 2)
    files.value = { ...bundle.files }
    selectedFile.value = 'plugin.json'
    dirty.value = false
  } catch (loadFailure) {
    loadError.value =
      loadFailure instanceof Error ? loadFailure.message : 'Unable to load the plugin.'
  } finally {
    loading.value = false
  }
}

async function saveBundle() {
  if (!pluginId.value || saving.value) return
  saving.value = true
  error.value = ''
  notice.value = ''
  try {
    let manifest: PluginManifest
    try {
      manifest = JSON.parse(manifestText.value) as PluginManifest
    } catch {
      throw new Error('The manifest is not valid JSON. Fix the syntax and save again.')
    }
    if (!manifest || typeof manifest !== 'object' || !manifest.id) {
      throw new Error('The manifest needs an id, name, version, navigation, and ui entry.')
    }
    await savePluginBundle(pluginId.value, { manifest, files: files.value })
    await ensurePlugins(true)
    const refreshed = await fetchPluginBundle(pluginId.value)
    manifestText.value = JSON.stringify(refreshed.manifest, null, 2)
    files.value = { ...refreshed.files }
    if (!fileList.value.includes(selectedFile.value)) {
      selectedFile.value = 'plugin.json'
    }
    dirty.value = false
    notice.value = 'Saved. The sidebar and plugin screens now use this version.'
  } catch (saveFailure) {
    error.value = saveFailure instanceof Error ? saveFailure.message : 'Unable to save the plugin.'
  } finally {
    saving.value = false
  }
}

function openPreview() {
  if (!plugin.value) return
  if (!plugin.value.enabled) {
    error.value = 'Enable the plugin before previewing it.'
    return
  }
  void router.push(`/plugins/${encodeURIComponent(plugin.value.id)}`)
}

async function toggleEnabled() {
  if (!plugin.value || toggling.value) return
  toggling.value = true
  error.value = ''
  try {
    const updated = await setPluginEnabled(plugin.value.id, !plugin.value.enabled)
    await ensurePlugins(true)
    notice.value = `${updated.name} is now ${updated.enabled ? 'enabled' : 'disabled'}.`
  } catch (toggleFailure) {
    error.value =
      toggleFailure instanceof Error ? toggleFailure.message : 'Unable to update the plugin.'
  } finally {
    toggling.value = false
  }
}

function openAddFile() {
  newFilePath.value = ''
  addError.value = ''
  addOpen.value = true
}

function addFile() {
  const path = newFilePath.value.trim()
  if (!/^[A-Za-z0-9][A-Za-z0-9._/-]{0,159}$/.test(path) || path.includes('..')) {
    addError.value = 'Use a relative path like ui/components/card.js.'
    return
  }
  if (path === 'plugin.json' || path in files.value) {
    addError.value = 'That file already exists.'
    return
  }
  files.value = { ...files.value, [path]: starterFile(path) }
  selectedFile.value = path
  addOpen.value = false
  markDirty()
}

function starterFile(path: string) {
  if (path.endsWith('.html')) {
    return (
      '<!doctype html>\n<html lang="en">\n  <head>\n    <meta charset="utf-8" />\n    <meta name="viewport" content="width=device-width, initial-scale=1" />\n    <link rel="stylesheet" href="styles.css" />\n  </head>\n  <body>\n    <main id="app"></main>\n' +
      '<script src="/api/plugins/runtime/sdk.js">' +
      '<' +
      '/script>\n<script src="app.js">' +
      '<' +
      '/script>\n  </body>\n</html>\n'
    )
  }
  if (path.endsWith('.js') || path.endsWith('.mjs')) {
    return "// Use the TxtFlow plugin SDK. See window.TxtFlow.ready in the README.\n"
  }
  if (path.endsWith('.css')) {
    return ':root {\n  color: var(--tf-ink);\n  background: var(--tf-bg);\n  font-family: var(--tf-font);\n}\n'
  }
  if (path.endsWith('.md')) {
    return '# Notes\n'
  }
  return ''
}

function confirmDeleteFile() {
  const path = deleteTarget.value
  if (!path) return
  const next = { ...files.value }
  delete next[path]
  files.value = next
  if (selectedFile.value === path) selectedFile.value = 'plugin.json'
  deleteTarget.value = null
  markDirty()
}

function onEditorKeydown(event: KeyboardEvent) {
  const target = event.target as HTMLTextAreaElement | null
  if (!target || target.tagName !== 'TEXTAREA') return

  if (event.key === 'Tab') {
    event.preventDefault()
    const start = target.selectionStart
    const end = target.selectionEnd
    const value = target.value
    const next = `${value.slice(0, start)}  ${value.slice(end)}`
    updateContent(next)
    void nextTick(() => {
      target.selectionStart = start + 2
      target.selectionEnd = start + 2
    })
  }
}

function onGlobalKeydown(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 's') {
    event.preventDefault()
    void saveBundle()
  }
}

function beforeUnload(event: BeforeUnloadEvent) {
  if (!dirty.value) return
  event.preventDefault()
  event.returnValue = ''
}

onBeforeRouteLeave(() => {
  if (!dirty.value) return true
  return window.confirm('You have unsaved changes in the plugin studio. Leave anyway?')
})

async function createPlugin() {
  const id = newId.value.trim().toLowerCase()
  if (!/^[a-z][a-z0-9-]{1,40}$/.test(id)) {
    createError.value = 'Use a lowercase id like my-plugin (letters, numbers, and dashes).'
    return
  }
  if (!newName.value.trim()) {
    createError.value = 'Give the plugin a name.'
    return
  }
  creating.value = true
  createError.value = ''
  try {
    const bundle = starterBundle(id, newName.value.trim(), newDescription.value.trim())
    await createPluginBundle({ ...bundle, enabled: false })
    dirty.value = false
    await ensurePlugins(true)
    await router.replace(`/plugins/studio/${id}`)
    notice.value = 'Starter plugin created. Review the manifest, edit the UI, then enable it.'
  } catch (createFailure) {
    createError.value =
      createFailure instanceof Error ? createFailure.message : 'Unable to create the plugin.'
  } finally {
    creating.value = false
  }
}

watch(pluginId, async (id) => {
  if (!id) {
    manifestText.value = ''
    files.value = {}
    selectedFile.value = 'plugin.json'
    dirty.value = false
    return
  }
  await loadBundle()
})

onMounted(async () => {
  window.addEventListener('keydown', onGlobalKeydown)
  window.addEventListener('beforeunload', beforeUnload)
  await ensurePlugins()
  if (pluginId.value && canManage.value) {
    await loadBundle()
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
  window.removeEventListener('beforeunload', beforeUnload)
})

function starterBundle(id: string, name: string, description: string): PluginBundle {
  const author = sessionState.user?.name || ''
  const safeName = name.replace(/[&<>"']/g, (character) => {
    return {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    }[character] as string
  })
  const manifest: PluginManifest = {
    schemaVersion: 1,
    id,
    name,
    version: '0.1.0',
    description,
    author,
    icon: 'notes',
    homepage: null,
    permissions: [],
    collections: [
      {
        name: 'notes',
        label: 'Notes',
        fields: [
          {
            key: 'title',
            label: 'Title',
            type: 'text',
            required: true,
            searchable: true,
            unique: false,
            maxLength: 120,
            options: [],
          },
          {
            key: 'body',
            label: 'Body',
            type: 'longtext',
            required: false,
            searchable: false,
            unique: false,
            maxLength: 2000,
            options: [],
          },
        ],
      },
    ],
    navigation: [{ label: 'Notes', icon: 'notes', page: 'notes' }],
    ui: { entry: 'ui/index.html' },
  }

  const html = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>${safeName}</title>
    <link rel="stylesheet" href="styles.css" />
  </head>
  <body>
    <main class="app">
      <header class="head">
        <p class="eyebrow">Starter plugin</p>
        <h1>${safeName}</h1>
        <p class="lede">This page is sandboxed. It talks to TxtFlow through the plugin SDK.</p>
      </header>
      <form class="compose" id="note-form">
        <input id="note-title" maxlength="120" placeholder="Note title" required />
        <textarea id="note-body" maxlength="2000" placeholder="Write something..." rows="3"></textarea>
        <button type="submit">Add note</button>
      </form>
      <p class="status" id="status" hidden></p>
      <section id="notes" class="notes"><p class="muted">Loading...</p></section>
    </main>
    <script src="/api/plugins/runtime/sdk.js"><\/script>
    <script src="app.js"><\/script>
  </body>
</html>
`

  const app = `(function () {
  'use strict'

  var SDK = window.TxtFlow
  var list = document.getElementById('notes')
  var form = document.getElementById('note-form')
  var title = document.getElementById('note-title')
  var body = document.getElementById('note-body')
  var status = document.getElementById('status')

  function escapeHtml(value) {
    return String(value || '').replace(/[&<>"']/g, function (character) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[character]
    })
  }

  function showError(message) {
    status.textContent = message || ''
    status.hidden = !message
  }

  function render(items) {
    if (!items.length) {
      list.innerHTML = '<p class="muted">No notes yet. Add one above.</p>'
      return
    }
    list.innerHTML = items
      .map(function (note) {
        return (
          '<article class="note"><div><h2>' +
          escapeHtml(note.data.title) +
          '</h2><p>' +
          escapeHtml(note.data.body || '') +
          '</p></div><button type="button" data-delete="' +
          escapeHtml(note.id) +
          '" aria-label="Delete note">Delete</button></article>'
        )
      })
      .join('')
  }

  async function load() {
    var page = await SDK.records.list('notes', { limit: 100, sort: '-createdAt' })
    render(page.items || [])
  }

  form.addEventListener('submit', async function (event) {
    event.preventDefault()
    var titleValue = title.value.trim()
    if (!titleValue) return
    var button = form.querySelector('button')
    button.disabled = true
    showError('')
    try {
      await SDK.records.create('notes', { title: titleValue, body: body.value.trim() })
      title.value = ''
      body.value = ''
      await load()
    } catch (error) {
      showError(error.message)
    } finally {
      button.disabled = false
    }
  })

  list.addEventListener('click', async function (event) {
    var button = event.target.closest('[data-delete]')
    if (!button) return
    try {
      await SDK.records.remove('notes', button.getAttribute('data-delete'))
      await load()
    } catch (error) {
      showError(error.message)
    }
  })

  SDK.ready.then(load).catch(function (error) {
    showError(error.message)
  })
})()
`

  const css = `:root {
  color-scheme: light;
  --ink: var(--tf-ink, #0b0d12);
  --muted: var(--tf-muted, #667085);
  --faint: var(--tf-faint, #98a2b3);
  --border: var(--tf-border, #e6e9ef);
  --surface: var(--tf-surface, #ffffff);
  --soft: var(--tf-surface-soft, #fafbfc);
  --accent: var(--tf-accent, #2f6bff);
  --danger: var(--tf-red, #f04438);
  --radius: var(--tf-radius, 18px);
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--tf-bg, #f5f6f8);
  color: var(--ink);
  font-family: var(--tf-font, Inter, system-ui, sans-serif);
  font-size: 14px;
}

.app { max-width: 860px; margin: 0 auto; padding: 28px 20px 40px; }
.eyebrow { margin: 0 0 4px; color: var(--faint); font-size: 10px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; }
h1 { margin: 0; font-size: 26px; letter-spacing: -0.5px; }
.lede { margin: 6px 0 20px; color: var(--muted); }
.compose { display: grid; gap: 8px; padding: 16px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); }
.compose input, .compose textarea { width: 100%; padding: 10px 12px; border: 1px solid var(--border); border-radius: 10px; font: inherit; }
.compose button { justify-self: start; padding: 9px 14px; border: 0; border-radius: 9px; background: var(--ink); color: #ffffff; font: inherit; font-weight: 600; cursor: pointer; }
.notes { display: grid; gap: 10px; margin-top: 16px; }
.note { display: flex; justify-content: space-between; gap: 14px; padding: 14px 16px; border: 1px solid var(--border); border-radius: 12px; background: var(--surface); }
.note h2 { margin: 0 0 3px; font-size: 14px; }
.note p { margin: 0; color: var(--muted); font-size: 12px; white-space: pre-wrap; }
.note button { align-self: flex-start; border: 0; background: none; color: var(--danger); font: inherit; font-size: 11px; font-weight: 600; cursor: pointer; }
.status { margin: 12px 0 0; padding: 9px 12px; border: 1px solid #ffd0cb; border-radius: 9px; background: var(--tf-red-soft, #fff0ee); color: #b42318; font-size: 12px; }
.muted { color: var(--faint); font-size: 12px; }
`

  const readme = `# ${name}

This is a TxtFlow plugin starter.

## Files

- \`plugin.json\` — the manifest: navigation, collections, and permissions.
- \`ui/index.html\` — the sandboxed screen shown in the dashboard.
- \`ui/app.js\` — reads and writes the \`notes\` collection through \`window.TxtFlow\`.
- \`ui/styles.css\` — uses theme variables supplied by the host.

## SDK basics

\`\`\`js
await TxtFlow.ready
await TxtFlow.records.list('notes', { q: 'search', limit: 50 })
await TxtFlow.records.create('notes', { title: 'Hello' })
await TxtFlow.records.update('notes', id, { title: 'Edited' })
await TxtFlow.records.remove('notes', id)
await TxtFlow.ui.navigate('notes')
\`\`\`

Add \`"messages:send"\` to \`permissions\` in the manifest to queue SMS with
\`TxtFlow.messages.send({ to, body })\`. Plugins can only use capabilities they
declare.

## Share

Export the plugin from the Plugins page. The JSON bundle contains the manifest and
every file; import it on another TxtFlow instance to share it.
`

  return {
    manifest,
    files: {
      'ui/index.html': html,
      'ui/app.js': app,
      'ui/styles.css': css,
      'README.md': readme,
    },
  }
}
</script>

<template>
  <WorkspaceShell
    title="Plugin studio"
    eyebrow="Extensions"
    description="Build a plugin inside TxtFlow: edit the manifest and HTML/JS, save, then preview it in the sandboxed runtime."
  >
    <template #actions>
      <router-link class="ui-btn ui-btn--secondary" to="/plugins">
        <ArrowLeft :size="15" />
        Plugins
      </router-link>
      <button
        v-if="pluginId"
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="!dirty || saving"
        @click="saveBundle"
      >
        <Save :size="15" />
        {{ saving ? 'Saving…' : 'Save' }}
      </button>
      <button
        v-if="pluginId"
        class="ui-btn ui-btn--secondary"
        type="button"
        :disabled="!plugin?.enabled"
        @click="openPreview"
      >
        <Play :size="15" />
        Preview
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

      <div v-if="!canManage" class="ui-card">
        <UiEmpty
          title="Workspace admins only"
          text="Only owners and admins can build or change plugins. Ask a workspace admin if you need a new extension."
        />
      </div>

      <div v-else-if="!pluginId" class="ui-studio-create">
        <section class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">New plugin</p>
              <h2 class="ui-card-title">Start from a working template</h2>
              <p class="ui-card-subtitle">
                The template defines a <code>notes</code> collection, a sandboxed screen, and a
                commented SDK example. You can rename everything after creating it.
              </p>
            </div>
          </div>
          <div class="ui-card-body ui-stack" style="gap: 14px">
            <div v-if="createError" class="ui-notice ui-notice--error">
              <CircleAlert :size="16" />
              <span>{{ createError }}</span>
            </div>
            <label class="ui-field">
              <span class="ui-label">Plugin id</span>
              <input
                v-model="newId"
                class="ui-input"
                type="text"
                maxlength="41"
                placeholder="my-plugin"
                autocomplete="off"
              />
              <span class="ui-help">
                Lowercase letters, numbers, and dashes. Used in URLs and the manifest. Cannot
                change after creation.
              </span>
            </label>
            <label class="ui-field">
              <span class="ui-label">Name</span>
              <input v-model="newName" class="ui-input" type="text" maxlength="80" />
            </label>
            <label class="ui-field">
              <span class="ui-label">Description</span>
              <textarea
                v-model="newDescription"
                class="ui-input"
                style="height: 84px; padding: 10px 11px; resize: vertical"
                maxlength="600"
                placeholder="What does this plugin do?"
              />
            </label>
            <div class="ui-row">
              <button
                class="ui-btn ui-btn--primary"
                type="button"
                :disabled="creating"
                @click="createPlugin"
              >
                {{ creating ? 'Creating…' : 'Create starter plugin' }}
              </button>
              <span class="ui-faint">Created disabled; enable it when you are ready to preview.</span>
            </div>
          </div>
        </section>

        <aside class="ui-card">
          <div class="ui-card-header">
            <div>
              <p class="ui-card-kicker">How it works</p>
              <h2 class="ui-card-title">Sandboxed by default</h2>
            </div>
            <span class="ui-stat-icon is-violet">
              <component :is="pluginIcon('sparkles')" :size="17" />
            </span>
          </div>
          <div class="ui-card-body ui-stack" style="gap: 12px">
            <p class="ui-card-subtitle">
              The plugin UI is an iframe with an opaque origin. It cannot read dashboard cookies
              or the surrounding page. The SDK is the only bridge.
            </p>
            <div class="ui-plugin-dev-list">
              <div>Records are scoped to the active workspace.</div>
              <div>Collections are validated against the manifest.</div>
              <div>Messaging requires the <code>messages:send</code> permission.</div>
            </div>
            <a class="ui-link" :href="siteLink('/docs/plugins/')" target="_blank" rel="noreferrer">
              Read the plugin guide
            </a>
          </div>
        </aside>
      </div>

      <div v-else-if="loading" class="ui-card ui-plugin-state">
        <UiSkeleton width="60%" height="18px" />
        <UiSkeleton width="100%" height="42px" />
        <UiSkeleton width="100%" height="260px" />
      </div>

      <div v-else-if="loadError" class="ui-card">
        <UiEmpty title="Could not open this plugin" :text="loadError">
          <template #actions>
            <router-link class="ui-btn ui-btn--secondary" to="/plugins">Back to plugins</router-link>
          </template>
        </UiEmpty>
      </div>

      <div v-else class="ui-studio">
        <aside class="ui-studio-files">
          <div class="ui-studio-plugin">
            <span class="ui-plugin-icon is-small">
              <component :is="pluginIcon(manifestIcon)" :size="17" :stroke-width="1.8" />
            </span>
            <div>
              <p class="ui-studio-plugin-name">{{ manifestName }}</p>
              <p class="ui-faint">
                {{ plugin?.version || 'unsaved' }} ·
                {{ plugin?.enabled ? 'enabled' : 'disabled' }}
              </p>
            </div>
          </div>

          <div class="ui-studio-files-head">
            <span>Files</span>
            <button class="ui-icon-btn" type="button" title="Add file" aria-label="Add file" @click="openAddFile">
              <FilePlus2 :size="15" />
            </button>
          </div>

          <nav class="ui-studio-file-list" aria-label="Plugin files">
            <button
              v-for="path in fileList"
              :key="path"
              class="ui-studio-file"
              :class="{ 'is-active': selectedFile === path }"
              type="button"
              @click="selectFile(path)"
            >
              <span>{{ path }}</span>
              <span v-if="path === 'plugin.json'" class="ui-chip ui-chip--violet">manifest</span>
              <span v-else-if="isEntryFile" class="ui-chip ui-chip--info">entry</span>
            </button>
          </nav>

          <div class="ui-studio-side-actions">
            <button
              v-if="plugin"
              class="ui-btn ui-btn--secondary ui-btn--sm ui-btn--wide"
              type="button"
              :disabled="toggling"
              @click="toggleEnabled"
            >
              <RefreshCw :size="13" />
              {{ plugin.enabled ? 'Disable plugin' : 'Enable plugin' }}
            </button>
            <p class="ui-help">
              Save before enabling. Disabled plugins keep their data.
            </p>
          </div>
        </aside>

        <section class="ui-studio-editor">
          <header class="ui-studio-editor-head">
            <div>
              <p class="ui-studio-path">{{ selectedFile }}</p>
              <p class="ui-faint">
                <span v-if="dirty">Unsaved changes</span>
                <span v-else>Saved</span>
                <span v-if="selectedFile !== 'plugin.json'"> · {{ selectedContent.length }} characters</span>
              </p>
            </div>
            <div class="ui-row">
              <button
                v-if="selectedFile !== 'plugin.json'"
                class="ui-btn ui-btn--danger-soft ui-btn--sm"
                type="button"
                @click="deleteTarget = selectedFile"
              >
                <Trash2 :size="13" />
                Delete file
              </button>
              <button
                class="ui-btn ui-btn--primary ui-btn--sm"
                type="button"
                :disabled="saving || !dirty"
                @click="saveBundle"
              >
                <Save :size="13" />
                {{ saving ? 'Saving…' : 'Save' }}
              </button>
            </div>
          </header>
          <textarea
            class="ui-studio-textarea"
            :value="selectedContent"
            spellcheck="false"
            autocapitalize="off"
            autocomplete="off"
            @input="onEditorInput"
            @keydown="onEditorKeydown"
          />
          <footer class="ui-studio-editor-foot">
            <span>Tab inserts two spaces · ⌘S saves</span>
            <a :href="siteLink('/docs/plugins/')" target="_blank" rel="noreferrer" class="ui-link">
              Manifest &amp; SDK guide
            </a>
          </footer>
        </section>
      </div>
    </div>

    <UiModal
      :open="addOpen"
      title="Add a file"
      subtitle="Use paths relative to the plugin root."
      @close="addOpen = false"
    >
      <div v-if="addError" class="ui-notice ui-notice--error">
        <CircleAlert :size="16" />
        <span>{{ addError }}</span>
      </div>
      <label class="ui-field">
        <span class="ui-label">File path</span>
        <input
          v-model="newFilePath"
          class="ui-input"
          type="text"
          maxlength="160"
          placeholder="ui/components/card.js"
          @keyup.enter="addFile"
        />
      </label>
      <p class="ui-help">
        Only text files are supported. Keep the bundle under 1 MB. The manifest itself is edited
        from the file list.
      </p>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="addOpen = false">
          Cancel
        </button>
        <button class="ui-btn ui-btn--primary" type="button" @click="addFile">Add file</button>
      </template>
    </UiModal>

    <UiModal
      :open="deleteTarget !== null"
      title="Delete this file?"
      subtitle="The file is removed from the draft. Save to apply the deletion."
      @close="deleteTarget = null"
    >
      <div class="ui-notice ui-notice--warning">
        <CircleAlert :size="16" />
        <span>
          <strong>{{ deleteTarget }}</strong> will be removed. If it is the manifest entry, update
          <code>ui.entry</code> before saving.
        </span>
      </div>
      <template #actions>
        <button class="ui-btn ui-btn--secondary" type="button" @click="deleteTarget = null">
          Cancel
        </button>
        <button class="ui-btn ui-btn--danger" type="button" @click="confirmDeleteFile">
          Delete file
        </button>
      </template>
    </UiModal>
  </WorkspaceShell>
</template>
