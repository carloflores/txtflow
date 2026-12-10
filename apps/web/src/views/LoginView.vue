<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import AuthShell from '../components/AuthShell.vue'
import { apiFetch } from '../services/api'
import { applySession, type AuthPayload } from '../services/session'

const router = useRouter()
const form = ref({ email: '', password: '' })
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const payload = await apiFetch<AuthPayload>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(form.value),
    })
    applySession(payload)
    await router.push('/dashboard')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to sign in.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell
    aside-title="One control plane for every message."
    asideText="Sign in to see your device, queue, delivery status, and API keys."
  >
    <div class="auth-copy">
      <p class="eyebrow">Login</p>
      <h2>Sign in</h2>
      <p class="auth-text">Access your workspace and gateway.</p>
    </div>

    <form class="auth-form" @submit.prevent="submit">
      <label>
        <span>Email</span>
        <input v-model="form.email" type="email" autocomplete="email" placeholder="name@example.com" />
      </label>
      <label>
        <span>Password</span>
        <input
          v-model="form.password"
          type="password"
          autocomplete="current-password"
          placeholder="••••••••"
        />
      </label>

      <p v-if="error" class="feedback error">{{ error }}</p>

      <button class="button primary" type="submit" :disabled="loading">
        {{ loading ? 'Signing in...' : 'Sign in' }}
      </button>
    </form>

    <p class="auth-switch">
      <router-link to="/forgot-password">Forgot password?</router-link>
      <span> · </span>
      No account yet?
      <router-link to="/signup">Create one</router-link>
    </p>
  </AuthShell>
</template>
