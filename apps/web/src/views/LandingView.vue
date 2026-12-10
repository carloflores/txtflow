<script setup lang="ts">
import PublicShell from '../components/PublicShell.vue'

const steps = [
  {
    number: '1',
    title: 'Create an account',
    description: 'Sign up and get a personal workspace. No credit card, no sales call.',
  },
  {
    number: '2',
    title: 'Connect your phone',
    description: 'Install the Android gateway, then scan the QR code from your dashboard.',
  },
  {
    number: '3',
    title: 'Send from web or API',
    description: 'Compose in the dashboard or call the API. Your own SIM does the sending.',
  },
]

const highlights = [
  {
    title: 'One app for everyone',
    description: 'No per-user API URLs, tokens, headers, or webhooks. Pair once; the server handles the rest.',
  },
  {
    title: 'Your phone, your SIM',
    description: 'Keep your current messaging app and carrier. TxtFlow runs beside it.',
  },
  {
    title: 'Web control plane',
    description: 'Devices, messages, status, API keys, and delivery history in one place.',
  },
  {
    title: 'Developer API',
    description: 'A clean HTTP API for sending SMS, with API keys and idempotency from the start.',
  },
  {
    title: 'Open source',
    description: 'Inspect the gateway, self-host the server, and verify the build you install.',
  },
  {
    title: 'Free to start',
    description: 'Use your own SIM and pay only your carrier. The hosted platform is free during beta.',
  },
]

const faqs = [
  {
    question: 'Do I need a second phone?',
    answer:
      'No. You can use your main Android phone. The app runs alongside your normal messaging app and only handles messages you send through TxtFlow.',
  },
  {
    question: 'Does TxtFlow read all my texts?',
    answer:
      'No. The gateway handles messages that arrive while it is connected and messages you send through the platform. It does not import your private SMS history.',
  },
  {
    question: 'Why is the app not on Google Play?',
    answer:
      'Google Play restricts apps that send SMS outside the default messaging role. TxtFlow ships a signed APK directly so the gateway can stay thin and separate from your normal messages app.',
  },
  {
    question: 'Can I use it for marketing?',
    answer:
      'TxtFlow is built for transactional and operational messages, not unsolicited bulk marketing. Respect consent, opt-outs, and your carrier’s rules.',
  },
]
</script>

<template>
  <PublicShell>
    <section class="landing-hero">
      <div class="landing-hero-inner">
        <p class="eyebrow">Phone-powered SMS platform</p>
        <h1>Turn your phone into an<br />SMS API. Managed from the web.</h1>
        <p class="landing-hero-sub">
          Install one Android gateway, scan a QR code, and send SMS from a clean
          dashboard or your own code. No per-user app configuration. Free and open
          source.
        </p>
        <div class="landing-hero-actions">
          <router-link class="button primary" to="/signup">Start free</router-link>
          <router-link class="button" to="/docs">Read the docs</router-link>
        </div>
      </div>
    </section>

    <section class="landing-section">
      <div class="landing-section-inner">
        <p class="eyebrow">How it works</p>
        <h2>Connected in three steps</h2>

        <div class="landing-steps">
          <div v-for="step in steps" :key="step.number" class="landing-step-card">
            <span class="landing-step-number">{{ step.number }}</span>
            <h3>{{ step.title }}</h3>
            <p>{{ step.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section landing-section-alt">
      <div class="landing-section-inner">
        <p class="eyebrow">The Android app</p>
        <h2>One build. No per-user setup.</h2>

        <div class="landing-download-card">
          <img src="/logo.svg" alt="TxtFlow logo" class="landing-download-logo" />
          <div class="landing-download-copy">
            <h3>TxtFlow Gateway</h3>
            <p>
              The signed APK for the new platform gateway is the next build. It will
              pair by QR or short code and receive all configuration from the server.
            </p>
            <router-link class="button primary" to="/download">
              Installation status
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section">
      <div class="landing-section-inner">
        <p class="eyebrow">What you get</p>
        <h2>A platform, not a pile of settings</h2>

        <div class="landing-features-grid">
          <div v-for="item in highlights" :key="item.title" class="landing-feature-card">
            <h3>{{ item.title }}</h3>
            <p>{{ item.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section">
      <div class="landing-section-inner">
        <p class="eyebrow">Common questions</p>
        <h2>Before you start</h2>

        <div class="landing-faq-list">
          <details v-for="faq in faqs" :key="faq.question" class="landing-faq-item">
            <summary>{{ faq.question }}</summary>
            <p>{{ faq.answer }}</p>
          </details>
        </div>
      </div>
    </section>

    <section class="landing-section landing-section-alt landing-cta">
      <div class="landing-section-inner landing-cta-inner">
        <h2>Ready to try it?</h2>
        <p>Create a free account and connect your first phone.</p>
        <div class="landing-hero-actions">
          <router-link class="button primary" to="/signup">Create account</router-link>
          <router-link class="button" to="/login">Login</router-link>
        </div>
      </div>
    </section>
  </PublicShell>
</template>
