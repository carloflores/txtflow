import { reactive } from 'vue'

import { fetchPlugins, type Plugin } from './plugins'

export const pluginState = reactive<{
  ready: boolean
  loading: boolean
  error: string
  plugins: Plugin[]
}>({
  ready: false,
  loading: false,
  error: '',
  plugins: [],
})

let inflight: Promise<void> | null = null

export function ensurePlugins(force = false) {
  if (pluginState.ready && !force) {
    return Promise.resolve()
  }
  if (inflight) {
    return inflight
  }

  pluginState.loading = true
  pluginState.error = ''

  inflight = fetchPlugins()
    .then((plugins) => {
      pluginState.plugins = plugins
      pluginState.error = ''
    })
    .catch((error: unknown) => {
      pluginState.error = error instanceof Error ? error.message : 'Unable to load plugins.'
    })
    .finally(() => {
      pluginState.ready = true
      pluginState.loading = false
      inflight = null
    })

  return inflight
}

export function enabledPlugins() {
  return pluginState.plugins.filter((plugin) => plugin.enabled)
}

export function resetPlugins() {
  pluginState.ready = false
  pluginState.loading = false
  pluginState.error = ''
  pluginState.plugins = []
  inflight = null
}
