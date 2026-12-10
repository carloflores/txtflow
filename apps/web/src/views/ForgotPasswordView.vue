<script setup lang="ts">
import { ref } from 'vue'

import AuthShell from '../components/AuthShell.vue'
import { apiFetch } from '../services/api'

const email = ref('')
const sent = ref(false)
const loading = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await apiFetch('/api/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email: email.value }),
    })
    sent.value = true
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to send the reset email.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell
    aside-title="Get back into your workspace."
    asideText="We will email a one-time link if an account exists for that address."
  >
    <div class="auth-copy">
      <p class="eyebrow">Password reset</p>
      <h2>Forgot password</h2>
      <p class="auth-text">
        {{ sent ? 'Check your inbox for the reset link.' : 'Enter the email on your account.' }}
      </p>
    </div>

    <form v-if="!sent" class="auth-form" @submit.prevent="submit">
      <label>
        <span>Email</span>
        <input v-model="email" type="email" autocomplete="email" placeholder="name@example.com" />
      </label>
      <p v-if="error" class="feedback error">{{ error }}</p>
      <button class="button primary" type="submit" :disabled="loading">
        {{ loading ? 'Sending...' : 'Send reset link' }}
      </button>
    </form>

    <p class="auth-switch">
      <router-link to="/login">Back to login</router-link>
    </p>
  </AuthShell>
</template>
