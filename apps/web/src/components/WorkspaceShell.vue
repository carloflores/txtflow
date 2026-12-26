<script setup lang="ts">
import {
  BookOpen,
  CircleHelp,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Puzzle,
  QrCode,
  Smartphone,
  X,
} from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { siteLink } from '../config'
import { apiFetch } from '../services/api'
import { pluginIcon } from '../services/pluginIcons'
import { enabledPlugins } from '../services/pluginState'
import { logoutSession, sessionState } from '../services/session'
import UiAvatar from './ui/UiAvatar.vue'

const props = defineProps<{
  title: string
  description: string
  eyebrow?: string
}>()

const route = useRoute()
const router = useRouter()
const sidebarOpen = ref(false)
const resending = ref(false)
const resendMessage = ref('')

const mainNav = [
  { label: 'Overview', to: '/dashboard', key: 'dashboard', icon: LayoutDashboard },
  { label: 'Devices', to: '/devices', key: 'devices', icon: Smartphone },
  { label: 'Messages', to: '/messages', key: 'messages', icon: MessageSquare },
  { label: 'API keys', to: '/api-keys', key: 'api-keys', icon: KeyRound },
]

const extensionNav = computed(() =>
  enabledPlugins().flatMap((plugin) =>
    plugin.navigation.map((item) => ({
      key: `${plugin.id}:${item.page || 'home'}`,
      label: item.label,
      to: `/plugins/${plugin.id}${item.page ? `/${item.page}` : ''}`,
      icon: item.icon,
      plugin: plugin.name,
    })),
  ),
)

const activeKey = computed(() => {
  if (route.path === '/plugins' || route.path.startsWith('/plugins/studio')) return 'plugins'
  if (route.path.startsWith('/plugins/')) return `plugin:${route.path}`
  if (route.path.startsWith('/devices')) return 'devices'
  if (route.path.startsWith('/messages')) return 'messages'
  if (route.path.startsWith('/api-keys')) return 'api-keys'
  if (route.path.startsWith('/onboarding')) return 'onboarding'
  return 'dashboard'
})

watch(
  () => route.path,
  () => {
    sidebarOpen.value = false
  },
)

async function logout() {
  await logoutSession()
  await router.push('/login')
}

async function resendVerification() {
  resending.value = true
  resendMessage.value = ''
  try {
    await apiFetch('/api/auth/resend-verification', { method: 'POST' })
    resendMessage.value = 'Verification email sent.'
  } catch (error) {
    resendMessage.value = error instanceof Error ? error.message : 'Could not send the email.'
  } finally {
    resending.value = false
  }
}
</script>

<template>
  <div class="ui-shell">
    <div v-if="sidebarOpen" class="ui-sidebar-overlay" @click="sidebarOpen = false" />

    <aside class="ui-sidebar" :class="{ 'is-open': sidebarOpen }" aria-label="Workspace navigation">
      <router-link class="ui-brand" to="/dashboard" aria-label="TxtFlow home">
        <span class="ui-brand-mark">
          <img src="/logo.svg" alt="" />
        </span>
        <span>
          <span class="ui-brand-name">TxtFlow</span>
          <span class="ui-brand-sub">Self-hosted</span>
        </span>
      </router-link>
      <button
        class="ui-icon-btn ui-sidebar-close"
        type="button"
        aria-label="Close navigation"
        @click="sidebarOpen = false"
      >
        <X :size="17" />
      </button>

      <div class="ui-workspace">
        <UiAvatar :name="sessionState.workspace?.name || sessionState.user?.name" />
        <div class="ui-workspace-copy">
          <span class="ui-workspace-name">{{ sessionState.workspace?.name || 'Personal workspace' }}</span>
          <span class="ui-workspace-role">{{ sessionState.workspace?.role || 'owner' }} workspace</span>
        </div>
      </div>

      <p class="ui-nav-label">Workspace</p>
      <nav class="ui-nav" aria-label="Workspace">
        <router-link
          v-for="item in mainNav"
          :key="item.key"
          :to="item.to"
          :class="['ui-nav-item', activeKey === item.key && 'is-active']"
          :aria-current="activeKey === item.key ? 'page' : undefined"
        >
          <component :is="item.icon" :size="17" :stroke-width="1.9" />
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <p class="ui-nav-label" style="margin-top: 20px">Extensions</p>
      <nav class="ui-nav" aria-label="Extensions">
        <router-link
          to="/plugins"
          :class="['ui-nav-item', activeKey === 'plugins' && 'is-active']"
          :aria-current="activeKey === 'plugins' ? 'page' : undefined"
        >
          <Puzzle :size="17" :stroke-width="1.9" />
          <span>Plugins</span>
        </router-link>
        <router-link
          v-for="item in extensionNav"
          :key="item.key"
          :to="item.to"
          :class="['ui-nav-item', route.path === item.to && 'is-active']"
          :aria-current="route.path === item.to ? 'page' : undefined"
          :title="item.plugin"
        >
          <component :is="pluginIcon(item.icon)" :size="17" :stroke-width="1.9" />
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <p class="ui-nav-label" style="margin-top: 20px">Setup</p>
      <nav class="ui-nav" aria-label="Setup">
        <router-link
          to="/onboarding"
          :class="['ui-nav-item', activeKey === 'onboarding' && 'is-active']"
          :aria-current="activeKey === 'onboarding' ? 'page' : undefined"
        >
          <QrCode :size="17" :stroke-width="1.9" />
          <span>Connect phone</span>
        </router-link>
      </nav>

      <div class="ui-sidebar-spacer" />

      <div class="ui-sidebar-cta">
        <div class="ui-sidebar-cta-icon">
          <Smartphone :size="17" :stroke-width="1.9" />
        </div>
        <p class="ui-sidebar-cta-title">Run a gateway</p>
        <p class="ui-sidebar-cta-text">
          Pair an Android phone and send from your own SIM.
        </p>
        <router-link class="ui-btn ui-btn--light ui-btn--sm" to="/onboarding">
          Connect a phone
        </router-link>
      </div>

      <div class="ui-sidebar-bottom">
        <a class="ui-sidebar-link" :href="siteLink('/docs/')" target="_blank" rel="noreferrer">
          <BookOpen :size="16" :stroke-width="1.9" />
          Documentation
        </a>
        <div class="ui-user">
          <UiAvatar :name="sessionState.user?.name" light />
          <div class="ui-user-copy">
            <span class="ui-user-name">{{ sessionState.user?.name }}</span>
            <span class="ui-user-email">{{ sessionState.user?.email }}</span>
          </div>
          <button class="ui-icon-btn" type="button" aria-label="Log out" title="Log out" @click="logout">
            <LogOut :size="15" />
          </button>
        </div>
      </div>
    </aside>

    <main class="ui-main">
      <header class="ui-topbar">
        <div class="ui-row" style="gap: 8px">
          <button
            class="ui-icon-btn ui-menu-btn"
            type="button"
            aria-label="Toggle navigation"
            :aria-expanded="sidebarOpen"
            @click="sidebarOpen = !sidebarOpen"
          >
            <Menu v-if="!sidebarOpen" :size="18" />
            <X v-else :size="18" />
          </button>
          <div class="ui-breadcrumb">
            <span>{{ sessionState.workspace?.name || 'Workspace' }}</span>
            <span class="ui-breadcrumb-sep">/</span>
            <strong>{{ props.title }}</strong>
          </div>
        </div>

        <div class="ui-topbar-actions">
          <a
            class="ui-icon-btn"
            :href="siteLink('/docs/')"
            target="_blank"
            rel="noreferrer"
            aria-label="Documentation"
            title="Documentation"
          >
            <CircleHelp :size="17" />
          </a>
          <UiAvatar :name="sessionState.user?.name" />
        </div>
      </header>

      <div class="ui-page">
        <div
          v-if="sessionState.user && !sessionState.user.emailVerified"
          class="ui-notice ui-notice--warning"
          style="margin-bottom: 18px; align-items: center; justify-content: space-between; flex-wrap: wrap"
        >
          <div class="ui-row" style="gap: 8px">
            <CircleHelp :size="17" />
            <span>
              <strong>Verify your email to finish setup.</strong>
              <span v-if="resendMessage" class="ui-faint"> {{ resendMessage }}</span>
            </span>
          </div>
          <button class="ui-btn ui-btn--secondary ui-btn--sm" type="button" :disabled="resending" @click="resendVerification">
            {{ resending ? 'Sending...' : 'Resend email' }}
          </button>
        </div>

        <header class="ui-page-header">
          <div class="ui-page-header-copy">
            <p class="ui-page-eyebrow">{{ props.eyebrow || 'Workspace' }}</p>
            <h1 class="ui-page-title">{{ props.title }}</h1>
            <p class="ui-page-subtitle">{{ props.description }}</p>
          </div>
          <div v-if="$slots.actions" class="ui-page-actions">
            <slot name="actions" />
          </div>
        </header>

        <slot />
      </div>
    </main>
  </div>
</template>
