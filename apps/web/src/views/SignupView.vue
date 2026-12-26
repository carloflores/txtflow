<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import AuthShell from '../components/AuthShell.vue'
import { apiFetch } from '../services/api'
import { ensureInstance } from '../services/instance'
import { applySession, type AuthPayload } from '../services/session'

const router = useRouter()

const form = ref({
  name: '',
  email: '',
  password: '',
  confirmPassword: '',
})
const error = ref('')
const loading = ref(false)

const passwordMismatch = computed(
  () => form.value.confirmPassword.length > 0 && form.value.password !== form.value.confirmPassword,
)

async function submit() {
  error.value = ''
  if (passwordMismatch.value) {
    error.value = 'Passwords do not match.'
    return
  }

  loading.value = true
  try {
    const payload = await apiFetch<AuthPayload>('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({
        name: form.value.name,
        email: form.value.email,
        password: form.value.password,
      }),
    })
    applySession(payload)
    void ensureInstance(true)
    await router.push('/onboarding')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to create the account.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell
    aside-title="Run your own SMS gateway without the setup maze."
    aside-text="Create the first account on this self-hosted instance, connect one Android phone, and send from the dashboard or an API."
  >
    <div class="auth-copy">
      <p class="eyebrow">Sign up</p>
      <h2>Create your account</h2>
      <p class="auth-text">
        The first account bootstraps this instance. Public signup closes afterward.
      </p>
    </div>

    <form class="auth-form" @submit.prevent="submit">
      <label>
        <span>Name</span>
        <input v-model="form.name" type="text" autocomplete="name" placeholder="Your name" />
      </label>
      <label>
        <span>Email</span>
        <input v-model="form.email" type="email" autocomplete="email" placeholder="name@example.com" />
      </label>
      <label>
        <span>Password</span>
        <input
          v-model="form.password"
          type="password"
          autocomplete="new-password"
          placeholder="At least 8 characters"
        />
      </label>
      <label>
        <span>Confirm password</span>
        <input
          v-model="form.confirmPassword"
          type="password"
          autocomplete="new-password"
          placeholder="Repeat the password"
        />
      </label>

      <p v-if="error" class="feedback error">{{ error }}</p>

      <button class="button primary" type="submit" :disabled="loading">
        {{ loading ? 'Creating...' : 'Create account' }}
      </button>
    </form>

    <p class="auth-switch">
      Already have an account?
      <router-link to="/login">Login</router-link>
    </p>
  </AuthShell>
</template>
