<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AuthShell from '../components/AuthShell.vue'
import { apiFetch } from '../services/api'

const route = useRoute()
const router = useRouter()
const token = typeof route.query.token === 'string' ? route.query.token : ''
if (token) void router.replace({ path: route.path })
const form = ref({ password: '', confirmPassword: '' })
const loading = ref(false)
const success = ref(false)
const error = ref('')

const mismatch = computed(
  () => form.value.confirmPassword.length > 0 && form.value.password !== form.value.confirmPassword,
)

async function submit() {
  error.value = ''
  if (!token) {
    error.value = 'This reset link is missing a token.'
    return
  }
  if (form.value.password.length < 8) {
    error.value = 'Use at least 8 characters.'
    return
  }
  if (mismatch.value) {
    error.value = 'Passwords do not match.'
    return
  }

  loading.value = true
  try {
    await apiFetch('/api/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ token, password: form.value.password }),
    })
    success.value = true
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to reset the password.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell
    aside-title="Choose a new password."
    asideText="Resetting your password signs out other sessions for safety."
  >
    <div class="auth-copy">
      <p class="eyebrow">Password reset</p>
      <h2>{{ success ? 'Password updated' : 'Set a new password' }}</h2>
      <p v-if="success" class="auth-text">You can sign in with the new password now.</p>
      <p v-else class="auth-text">Use at least 8 characters.</p>
    </div>

    <form v-if="!success" class="auth-form" @submit.prevent="submit">
      <label>
        <span>New password</span>
        <input v-model="form.password" type="password" autocomplete="new-password" />
      </label>
      <label>
        <span>Confirm password</span>
        <input v-model="form.confirmPassword" type="password" autocomplete="new-password" />
      </label>
      <p v-if="error" class="feedback error">{{ error }}</p>
      <button class="button primary" type="submit" :disabled="loading">
        {{ loading ? 'Saving...' : 'Save password' }}
      </button>
    </form>

    <p class="auth-switch">
      <router-link to="/login">Back to login</router-link>
    </p>
  </AuthShell>
</template>
