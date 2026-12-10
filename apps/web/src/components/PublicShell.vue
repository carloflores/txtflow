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
          <router-link class="footer-brand" to="/" aria-label="TxtFlow home">
            <span class="site-brand-mark">
              <img src="/logo.svg" alt="" />
            </span>
            <span>TxtFlow</span>
          </router-link>
          <p class="marketing-footer-copy">
            Turn your own Android phone into an SMS gateway. Manage it from the web,
            keep your SIM, and keep your current messaging app.
          </p>
          <p class="marketing-footer-note">Free during beta · Android 8+ · Direct APK</p>
        </div>

        <div class="marketing-footer-columns">
          <nav class="marketing-footer-col" aria-label="Product">
            <p>Product</p>
            <router-link to="/docs">Documentation</router-link>
            <router-link to="/docs/api">API reference</router-link>
            <router-link to="/download">Android app</router-link>
          </nav>
          <nav class="marketing-footer-col" aria-label="Developers">
            <p>Developers</p>
            <router-link to="/docs/build-with-txtflow">Integration guide</router-link>
            <router-link to="/docs/ai-assisted-integration">AI-assisted setup</router-link>
            <router-link to="/docs/integration-recipes">Recipes</router-link>
          </nav>
          <nav class="marketing-footer-col" aria-label="Company">
            <p>Company</p>
            <router-link to="/privacy">Privacy</router-link>
            <router-link to="/terms">Terms</router-link>
            <a href="mailto:hello@carlodflores.me">Contact</a>
          </nav>
        </div>
      </div>
      <div class="marketing-footer-bottom">
        <span>© 2026 TxtFlow contributors · Open source.</span>
        <span>Your phone. Your SIM. Your SMS API.</span>
      </div>
    </footer>
  </div>
</template>
