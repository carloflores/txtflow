<script setup lang="ts">
import SiteHeader from './SiteHeader.vue'
</script>

<template>
  <div class="marketing-page">
    <SiteHeader />

    <main>
      <slot />
    </main>

    <footer class="marketing-footer" aria-label="Site footer">
      <div class="marketing-footer-inner">
        <div class="marketing-footer-brand">
          <p class="eyebrow">TxtFlow</p>
          <p class="marketing-footer-copy">
            Turn your own Android phone into an SMS gateway. Manage it from the web,
            keep your SIM, and keep your current messaging app.
          </p>
          <p class="marketing-footer-note">Free during beta · Android 8+ · Direct APK</p>
        </div>

        <nav class="marketing-footer-links" aria-label="Footer navigation">
          <router-link to="/docs">Documentation</router-link>
          <router-link to="/docs/api">API</router-link>
          <router-link to="/download">Android app</router-link>
          <router-link to="/privacy">Privacy</router-link>
          <router-link to="/terms">Terms</router-link>
          <a href="mailto:hello@carlodflores.me">Support</a>
        </nav>
      </div>
      <div class="marketing-footer-bottom">
        <span>© 2026 TxtFlow contributors · Open source.</span>
        <span>Built for low-volume transactional SMS.</span>
      </div>
    </footer>
  </div>
</template>
