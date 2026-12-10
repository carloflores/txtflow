<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AuthShell from '../components/AuthShell.vue'
import { apiFetch } from '../services/api'
import { ensureSession, sessionState } from '../services/session'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const verified = ref(false)
const error = ref('')

onMounted(async () => {
  const token = typeof route.query.token === 'string' ? route.query.token : ''
  if (token) void router.replace({ path: route.path })
  if (!token) {
    error.value = 'This verification link is missing a token.'
    loading.value = false
    return
  }

  try {
    await apiFetch('/api/auth/verify-email', {
      method: 'POST',
      body: JSON.stringify({ token }),
    })
    verified.value = true
    if (sessionState.user) {
      await ensureSession(true)
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to verify this email.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <AuthShell
    aside-title="Verify once, then connect your phone."
    asideText="Email verification protects your workspace and lets us send you important delivery notices."
  >
    <div class="auth-copy">
      <p class="eyebrow">Email verification</p>
      <h2>{{ loading ? 'Checking your link' : verified ? 'Email verified' : 'Verification failed' }}</h2>
      <p v-if="loading" class="auth-text">One moment.</p>
      <p v-else-if="verified" class="auth-text">
        Your email is confirmed. You can continue to the dashboard.
      </p>
      <p v-else class="feedback error">{{ error }}</p>
    </div>

    <div v-if="!loading" class="stack-md">
      <router-link v-if="verified" class="button primary" to="/dashboard">
        Open dashboard
      </router-link>
      <router-link v-else class="button" to="/login">Back to login</router-link>
    </div>
  </AuthShell>
</template>
