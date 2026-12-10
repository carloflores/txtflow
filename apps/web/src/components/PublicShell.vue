<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { sessionState } from '../services/session'

const route = useRoute()
const router = useRouter()

const actionRoute = computed(() => (sessionState.user ? '/dashboard' : '/login'))
const actionLabel = computed(() => (sessionState.user ? 'Open dashboard' : 'Login'))
const menuOpen = ref(false)

router.afterEach(() => {
  menuOpen.value = false
})
</script>

<template>
  <div class="marketing-page">
    <header class="marketing-header">
      <div class="marketing-header-inner">
        <router-link class="marketing-logo" to="/" aria-label="TxtFlow home">
          <img src="/logo.svg" alt="" class="marketing-logo-img" />
          <span>TxtFlow</span>
        </router-link>

        <button
          class="mobile-menu-toggle"
          type="button"
          :aria-expanded="menuOpen"
          aria-controls="mobile-nav"
          aria-label="Toggle navigation menu"
          @click="menuOpen = !menuOpen"
        >
          <span class="mobile-menu-icon" :class="{ 'is-open': menuOpen }">
            <span></span>
            <span></span>
            <span></span>
          </span>
        </button>

        <nav
          id="mobile-nav"
          class="marketing-nav"
          :class="{ 'is-open': menuOpen }"
          aria-label="Main navigation"
        >
          <router-link :class="['marketing-nav-link', route.path === '/' && 'is-active']" to="/">
            Home
          </router-link>
          <router-link :class="['marketing-nav-link', route.path.startsWith('/docs') && 'is-active']" to="/docs">
            Docs
          </router-link>
          <router-link :class="['marketing-nav-link', route.path.startsWith('/download') && 'is-active']" to="/download">
            Android app
          </router-link>
          <router-link class="marketing-nav-link" to="/signup">Create account</router-link>
          <router-link class="marketing-nav-link mobile-nav-action" :to="actionRoute">
            {{ actionLabel }}
          </router-link>
        </nav>

        <div class="marketing-header-actions">
          <router-link class="button" :to="actionRoute">{{ actionLabel }}</router-link>
        </div>
      </div>
    </header>

    <main>
      <slot />
    </main>

    <footer class="marketing-footer" aria-label="Site footer">
      <div class="marketing-footer-inner">
        <div>
          <p class="eyebrow">TxtFlow</p>
          <p class="marketing-footer-copy">
            Turn your own Android phone into an SMS gateway. Manage it from the web,
            keep your SIM, and keep your current messaging app.
          </p>
        </div>

        <nav class="marketing-footer-links" aria-label="Footer navigation">
          <router-link to="/docs">Documentation</router-link>
          <router-link to="/download">Install Android app</router-link>
          <router-link to="/signup">Create account</router-link>
          <router-link to="/login">Login</router-link>
        </nav>
      </div>
    </footer>
  </div>
</template>
