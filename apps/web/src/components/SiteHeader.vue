<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { sessionState } from '../services/session'

const route = useRoute()
const menuOpen = ref(false)

const navItems = [
  { label: 'Home', to: '/', active: (path: string) => path === '/' },
  {
    label: 'Docs',
    to: '/docs',
    active: (path: string) =>
      path.startsWith('/docs') && !path.startsWith('/docs/api') && !path.startsWith('/docs/faq'),
  },
  { label: 'Android app', to: '/download', active: (path: string) => path === '/download' },
  { label: 'API', to: '/docs/api', active: (path: string) => path.startsWith('/docs/api') },
  { label: 'FAQ', to: '/docs/faq', active: (path: string) => path.startsWith('/docs/faq') },
]

const actionRoute = computed(() => (sessionState.user ? '/dashboard' : '/login'))
const actionLabel = computed(() => (sessionState.user ? 'Open dashboard' : 'Login'))

watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
  },
)
</script>

<template>
  <header class="marketing-header">
    <div class="marketing-header-inner">
      <router-link class="marketing-logo" to="/" aria-label="TxtFlow home">
        <span class="site-brand-mark">
          <img src="/logo.svg" alt="" />
        </span>
        <span>TxtFlow</span>
      </router-link>

      <button
        class="mobile-menu-toggle"
        type="button"
        :aria-expanded="menuOpen"
        aria-controls="site-nav"
        aria-label="Toggle navigation menu"
        @click="menuOpen = !menuOpen"
      >
        <span class="mobile-menu-icon" :class="{ 'is-open': menuOpen }">
          <span></span>
          <span></span>
          <span></span>
        </span>
      </button>

      <nav id="site-nav" class="marketing-nav" :class="{ 'is-open': menuOpen }" aria-label="Main navigation">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :class="['marketing-nav-link', item.active(route.path) && 'is-active']"
          :to="item.to"
        >
          {{ item.label }}
        </router-link>
        <router-link class="marketing-nav-link mobile-nav-action" :to="actionRoute">
          {{ actionLabel }}
        </router-link>
      </nav>

      <div class="marketing-header-actions">
        <template v-if="sessionState.user">
          <router-link class="button primary" to="/dashboard">Open dashboard</router-link>
        </template>
        <template v-else>
          <router-link class="button" to="/login">Login</router-link>
          <router-link class="button primary" to="/signup">Start free</router-link>
        </template>
      </div>
    </div>
  </header>
</template>
