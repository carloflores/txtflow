<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AuthShell from '../components/AuthShell.vue'
import { apiFetch } from '../services/api'
import { instanceState } from '../services/instance'
import { applySession, type AuthPayload } from '../services/session'

const route = useRoute()
const router = useRouter()
const form = ref({ email: '', password: '' })
const error = ref('')
const loading = ref(false)

const signupClosed = computed(() => route.query.closed === '1')

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const payload = await apiFetch<AuthPayload>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(form.value),
    })
    applySession(payload)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard'
    await router.push(redirect)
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
    aside-text="Sign in to see your device, queue, delivery status, and API keys."
  >
    <div class="auth-copy">
      <p class="eyebrow">Login</p>
      <h2>Sign in</h2>
      <p class="auth-text">Access your workspace and gateway.</p>
    </div>

    <p v-if="signupClosed" class="feedback">
      Signup is closed on this instance. Ask the administrator to create an account
      or enable signup temporarily.
    </p>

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
      <template v-if="instanceState.signupOpen">
        <span> · </span>
        No account yet?
        <router-link to="/signup">Create one</router-link>
      </template>
    </p>
  </AuthShell>
</template>
