<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { apiFetch } from '../services/api'
import { logoutSession, sessionState } from '../services/session'

const props = defineProps<{
  title: string
  description: string
  asidePosition?: 'start' | 'end'
}>()

const route = useRoute()
const router = useRouter()
const sidebarOpen = ref(false)
const resending = ref(false)
const resendMessage = ref('')

const navItems = [
  { label: 'Overview', to: '/dashboard', key: 'dashboard' },
  { label: 'Devices', to: '/devices', key: 'devices' },
  { label: 'Messages', to: '/messages', key: 'messages' },
  { label: 'API keys', to: '/api-keys', key: 'api-keys' },
  { label: 'Connect phone', to: '/onboarding', key: 'onboarding' },
]

const activeKey = computed(() => {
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
  <div class="crm-page">
    <div class="crm-app">
      <div v-if="sidebarOpen" class="crm-sidebar-overlay" @click="sidebarOpen = false"></div>

      <aside
        id="crm-sidebar"
        class="crm-sidebar"
        :class="{ 'is-open': sidebarOpen }"
        aria-label="Workspace navigation"
      >
        <router-link class="crm-logo-wrap" to="/dashboard" aria-label="TxtFlow dashboard">
          <span class="crm-brand-row">
            <img src="/logo.png" alt="" class="crm-logo-img" />
            <strong class="crm-brand-name">TxtFlow</strong>
          </span>
          <p class="crm-logo-sub">SMS platform</p>
        </router-link>

        <nav class="crm-nav" aria-label="Main navigation">
          <router-link
            v-for="item in navItems"
            :key="item.key"
            :to="item.to"
            :class="['crm-nav-item', activeKey === item.key && 'is-active']"
            :aria-current="activeKey === item.key ? 'page' : undefined"
          >
            <span class="crm-nav-marker" aria-hidden="true" />
            <span>{{ item.label }}</span>
          </router-link>
        </nav>

        <div class="crm-sidebar-bottom">
          <router-link class="crm-side-button" to="/docs">Documentation</router-link>
          <button class="crm-side-button" type="button" @click="logout">Logout</button>
        </div>
      </aside>

      <main class="crm-main">
        <header class="crm-topbar">
          <button
            class="crm-menu-toggle"
            type="button"
            :aria-expanded="sidebarOpen"
            aria-controls="crm-sidebar"
            aria-label="Toggle sidebar menu"
            @click="sidebarOpen = !sidebarOpen"
          >
            <span class="mobile-menu-icon" :class="{ 'is-open': sidebarOpen }">
              <span></span>
              <span></span>
              <span></span>
            </span>
          </button>

          <div class="crm-topbar-meta">
            <span class="crm-topbar-pill">{{ sessionState.workspace?.name }}</span>
            <span class="crm-topbar-pill">{{ sessionState.user?.email }}</span>
          </div>
        </header>

        <section
          v-if="sessionState.user && !sessionState.user.emailVerified"
          class="crm-verify-banner"
        >
          <div>
            <strong>Verify your email to finish setup.</strong>
            <p>We sent a verification link when you signed up.</p>
          </div>
          <div class="crm-verify-actions">
            <span v-if="resendMessage" class="muted">{{ resendMessage }}</span>
            <button class="crm-button crm-button-secondary" type="button" :disabled="resending" @click="resendVerification">
              {{ resending ? 'Sending...' : 'Resend email' }}
            </button>
          </div>
        </section>

        <section class="crm-profile-header">
          <div class="crm-profile-copy">
            <p class="crm-overline">{{ sessionState.workspace?.name || 'Workspace' }}</p>
            <h1>{{ props.title }}</h1>
            <p>{{ props.description }}</p>
          </div>

          <div class="crm-profile-side">
            <div class="crm-avatar">{{ sessionState.user?.name?.slice(0, 1) || 'T' }}</div>
            <div>
              <strong>{{ sessionState.user?.name }}</strong>
              <p>{{ sessionState.user?.createdAt ? 'Workspace active' : 'Account' }}</p>
            </div>
            <slot name="header-actions" />
          </div>
        </section>

        <section
          class="crm-content-area"
          :class="{ 'is-single': !$slots.aside, 'is-aside-end': props.asidePosition === 'end' }"
        >
          <aside v-if="$slots.aside" class="crm-activity-panel">
            <slot name="aside" />
          </aside>

          <section class="crm-main-panel">
            <slot />
          </section>
        </section>
      </main>
    </div>
  </div>
</template>
