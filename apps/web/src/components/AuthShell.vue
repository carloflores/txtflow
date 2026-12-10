<script setup lang="ts">
withDefaults(
  defineProps<{
    asideTitle?: string
    asideText?: string
  }>(),
  {
    asideTitle: 'Your phone. Your SIM. Your SMS API.',
    asideText:
      'TxtFlow is a control plane for an Android SMS gateway. One app pairs with your account by QR, and the server handles the rest.',
  },
)
</script>

<template>
  <div class="auth-page">
    <div class="auth-shell">
      <aside class="auth-aside">
        <div>
          <router-link class="auth-brand" to="/" aria-label="TxtFlow home">
            <img src="/logo.svg" alt="" />
            <span>TxtFlow</span>
          </router-link>
          <h1>{{ asideTitle }}</h1>
          <p class="auth-text">{{ asideText }}</p>
        </div>

        <div class="auth-graphic-grid">
          <div class="auth-stat-card">
            <span>One app</span>
            <strong>QR pairing</strong>
            <small>No API URL, token, or header setup for each user.</small>
          </div>
          <div class="auth-stat-card">
            <span>Your SIM</span>
            <strong>Your number</strong>
            <small>Keep your normal messaging app and carrier plan.</small>
          </div>
          <div class="auth-stat-card auth-stat-card-wide">
            <span>Web managed</span>
            <strong>Send, receive, track</strong>
            <div class="auth-bars">
              <i />
              <i />
              <i />
              <i />
            </div>
          </div>
        </div>
      </aside>

      <section class="auth-panel">
        <slot />
      </section>
    </div>
  </div>
</template>
