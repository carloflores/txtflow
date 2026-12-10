<script setup lang="ts">
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Code2,
  KeyRound,
  LifeBuoy,
  LockKeyhole,
  MessageSquare,
  QrCode,
  Smartphone,
  Sparkles,
} from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import PublicShell from '../components/PublicShell.vue'

type Release = {
  version: string
  downloadUrl: string
  sizeBytes: number
  sha256: string
  publishedAt: string
}

const release = ref<Release | null>(null)
const steps = [
  {
    number: '1',
    title: 'Create an account',
    description: 'Get a personal workspace in seconds. No credit card and no sales call.',
  },
  {
    number: '2',
    title: 'Install and pair',
    description: 'Install one Android app, scan the QR, and grant SMS permissions.',
  },
  {
    number: '3',
    title: 'Send and track',
    description: 'Compose from the web or call the API. Follow every status to delivery.',
  },
]

const features = [
  {
    title: 'One app for everyone',
    description: 'No per-user API URLs, tokens, headers, or webhooks. Pair once; the server configures the rest.',
    icon: Smartphone,
  },
  {
    title: 'Your phone, your SIM',
    description: 'Keep your carrier and your normal messaging app. Messages leave from your number.',
    icon: MessageSquare,
  },
  {
    title: 'Server-driven config',
    description: 'Polling, preferred SIM, and permissions are managed from the dashboard, not on the phone.',
    icon: QrCode,
  },
  {
    title: 'Delivery visibility',
    description: 'See queued, sending, sent, delivered, and failed — with clear failure reasons.',
    icon: CheckCircle2,
  },
  {
    title: 'Developer API',
    description: 'A small HTTP API with workspace keys, idempotency, and a documented device protocol.',
    icon: Code2,
  },
  {
    title: 'Free and open source',
    description: 'Use the hosted beta for free. Inspect the app and platform source, and self-host later.',
    icon: Sparkles,
  },
]

const faqs = [
  {
    question: 'Do I need a second phone?',
    answer:
      'No. You can use your main Android phone. TxtFlow runs beside your normal messaging app and only handles messages received while the gateway is connected.',
  },
  {
    question: 'Does TxtFlow read all my texts?',
    answer:
      'No. It does not import your SMS history, read the existing inbox, or require the default-SMS role. It forwards messages received while the gateway is installed, paired, permissioned, and connected.',
  },
  {
    question: 'Why is the app not on Google Play?',
    answer:
      'Google Play restricts apps that send SMS outside the default messaging role. TxtFlow ships a signed APK directly, with checksums and a signing-certificate fingerprint. The app stays beside your normal messages app.',
  },
  {
    question: 'Is it really free?',
    answer:
      'The hosted beta is free. Your carrier still charges for SMS according to your mobile plan. TxtFlow does not charge per message during beta.',
  },
  {
    question: 'Can I use it for marketing?',
    answer:
      'Only with consent and opt-outs. TxtFlow is built for transactional and operational messages, not unsolicited bulk marketing. Carrier and anti-spam rules still apply.',
  },
  {
    question: 'Does it work on iPhone?',
    answer:
      'The gateway app is Android-only because of Android SMS permissions. The web dashboard and API work in any modern browser.',
  },
]

const downloadHref = computed(() => release.value?.downloadUrl || '/download')
const downloadLabel = computed(() =>
  release.value ? `Download v${release.value.version}` : 'Installation guide',
)
const releaseSize = computed(() => {
  if (!release.value) return ''
  return `${(release.value.sizeBytes / (1024 * 1024)).toFixed(1)} MB`
})

onMounted(async () => {
  setupRevealMotion()
  try {
    const response = await fetch('/releases/android.json', { cache: 'no-store' })
    if (!response.ok) return
    release.value = (await response.json()) as Release
  } catch {
    release.value = null
  }
})

let revealObserver: IntersectionObserver | null = null

function setupRevealMotion() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  if (!('IntersectionObserver' in window)) return

  revealObserver = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        entry.target.classList.add('is-revealed')
        revealObserver?.unobserve(entry.target)
      }
    },
    { threshold: 0.12, rootMargin: '0px 0px -8% 0px' },
  )

  const targets = document.querySelectorAll<HTMLElement>(
    [
      '.landing-section .landing-section-inner > .eyebrow',
      '.landing-section .landing-section-inner > h2',
      '.landing-section .landing-section-inner > .landing-section-copy',
      '.landing-section .landing-section-inner > .landing-docs-all',
      '.landing-section .landing-section-inner > .landing-faq-more',
      '.landing-api-grid > *',
      '.landing-step-card',
      '.landing-feature-card',
      '.landing-trust-card',
      '.landing-doc-card',
      '.landing-faq-item',
      '.landing-download-card',
      '.landing-check-list > li',
    ].join(', '),
  )

  for (const element of targets) {
    // Only hide content that is still below the fold, so anything already on
    // screen (or reached through an anchor link) stays visible.
    if (element.getBoundingClientRect().top < window.innerHeight * 0.94) continue
    const siblings = element.parentElement ? Array.from(element.parentElement.children) : []
    const index = Math.max(0, siblings.indexOf(element))
    element.style.setProperty('--reveal-delay', `${Math.min(index, 6) * 55}ms`)
    element.classList.add('reveal')
    revealObserver.observe(element)
  }
}

onBeforeUnmount(() => {
  revealObserver?.disconnect()
  revealObserver = null
})
</script>

<template>
  <PublicShell>
    <section class="landing-hero">
      <div class="landing-hero-inner landing-hero-grid">
        <div class="landing-hero-copy">
          <p class="eyebrow">Your phone. Your SIM. Your SMS API.</p>
          <h1>Turn an Android phone into an SMS gateway you control.</h1>
          <p class="landing-hero-sub">
            Install one gateway, scan a QR, and send or receive SMS from a clean web
            dashboard or your own code. No per-user app builds. Free during beta.
          </p>
          <div class="landing-hero-actions">
            <router-link class="button primary" to="/signup">Start free</router-link>
            <router-link class="button" to="/docs">Read the docs</router-link>
          </div>
          <div class="landing-hero-chips">
            <span><CheckCircle2 :size="13" /> Free during beta</span>
            <span><Smartphone :size="13" /> Android 8+</span>
            <span><LockKeyhole :size="13" /> Signed updates</span>
            <span><Code2 :size="13" /> Open source</span>
          </div>
        </div>

        <div class="landing-hero-visual" aria-hidden="true">
          <div class="hero-product">
            <div class="hero-product-bar">
              <span class="hero-dots"><i /><i /><i /></span>
              <span class="hero-url">app.txtflow.example/dashboard</span>
              <span class="hero-live"><i /> Live</span>
            </div>
            <div class="hero-product-body">
              <aside class="hero-product-side">
                <span class="hero-side-brand">TxtFlow</span>
                <span class="hero-side-item is-active">Overview</span>
                <span class="hero-side-item">Devices</span>
                <span class="hero-side-item">Messages</span>
                <span class="hero-side-item">API keys</span>
                <span class="hero-side-spacer" />
                <span class="hero-side-device"><i /> Demo Pixel</span>
              </aside>
              <div class="hero-product-main">
                <div class="hero-product-head">
                  <div>
                    <span class="hero-kicker">Dashboard</span>
                    <strong>Overview</strong>
                  </div>
                  <span class="hero-pill">1/1 online</span>
                </div>
                <div class="hero-product-stats">
                  <div><span>Messages today</span><strong>128</strong><small>+18%</small></div>
                  <div><span>Delivery rate</span><strong>99.2%</strong><small>healthy</small></div>
                  <div><span>In the queue</span><strong>0</strong><small>caught up</small></div>
                </div>
                <div class="hero-chart">
                  <span style="height: 26%" />
                  <span style="height: 38%" />
                  <span style="height: 32%" />
                  <span style="height: 54%" />
                  <span style="height: 48%" />
                  <span style="height: 72%" />
                  <span style="height: 64%" />
                  <span style="height: 84%" />
                  <span style="height: 70%" />
                  <span style="height: 96%" />
                </div>
                <div class="hero-feed">
                  <div class="hero-feed-row">
                    <span class="hero-feed-icon"><MessageSquare :size="12" /></span>
                    <span class="hero-feed-copy"><strong>+639171234567</strong><small>Your appointment is confirmed.</small></span>
                    <span class="hero-chip is-green">Delivered</span>
                  </div>
                  <div class="hero-feed-row">
                    <span class="hero-feed-icon is-in"><MessageSquare :size="12" /></span>
                    <span class="hero-feed-copy"><strong>+639988887777</strong><small>Thanks! See you at 10:30.</small></span>
                    <span class="hero-chip is-blue">Received</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div class="hero-float">
            <span class="hero-float-icon"><KeyRound :size="14" /></span>
            <div><strong>API ready</strong><span>POST /v1/messages</span></div>
          </div>
        </div>
      </div>
    </section>

    <section id="how-it-works" class="landing-section">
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
        <p class="eyebrow">What you get</p>
        <h2>A platform, not a pile of settings</h2>
        <div class="landing-features-grid">
          <div v-for="item in features" :key="item.title" class="landing-feature-card">
            <span class="landing-feature-icon"><component :is="item.icon" :size="18" /></span>
            <h3>{{ item.title }}</h3>
            <p>{{ item.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <section id="developers" class="landing-section">
      <div class="landing-section-inner">
        <div class="landing-api-grid">
          <div>
            <p class="eyebrow">For developers</p>
            <h2>A small API for your own workflows.</h2>
            <p class="landing-section-copy">
              Create a workspace API key, send a message, and follow its status. Use
              idempotency keys so retries never duplicate an SMS. Build your own
              gateway client against the documented device protocol.
            </p>
            <ul class="landing-check-list">
              <li><CheckCircle2 :size="15" /> Workspace-scoped API keys with explicit scopes.</li>
              <li><CheckCircle2 :size="15" /> Idempotent sends and consistent errors.</li>
              <li><CheckCircle2 :size="15" /> Delivery status by message ID.</li>
              <li><CheckCircle2 :size="15" /> Device protocol documented end to end.</li>
            </ul>
            <router-link class="button" to="/docs/api">Open API documentation <ArrowRight :size="14" /></router-link>
          </div>
          <div class="landing-code-card">
            <div class="landing-code-head">
              <span><i /><i /><i /></span>
              <span>send-sms.sh</span>
            </div>
            <pre class="landing-code"><code>curl -X POST https://your-txtflow.example/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: order-1042" \
  -d '{
    "to": "+639171234567",
    "body": "Your order is ready for pickup."
  }'</code></pre>
            <div class="landing-code-foot">
              <span class="hero-chip is-green">201 Created</span>
              <span>status: queued</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="android-app" class="landing-section landing-section-alt">
      <div class="landing-section-inner">
        <p class="eyebrow">The Android app</p>
        <h2>One build. No per-user setup.</h2>
        <div class="landing-download-card">
          <div class="landing-download-main">
            <div class="landing-download-brand">
              <span class="landing-download-mark">
                <img src="/favicon.svg" alt="" />
              </span>
              <div>
                <h3>TxtFlow Gateway</h3>
                <span>Official Android build</span>
              </div>
            </div>
            <p>
              Install once, scan a pairing code, and let the server handle polling,
              SIM preference, and configuration. No API URLs or secret headers on the
              phone.
            </p>
            <div class="landing-download-actions">
              <a class="button primary" :href="downloadHref" download>{{ downloadLabel }}</a>
              <router-link class="button" to="/docs/android-app">Install guide</router-link>
            </div>
          </div>
          <aside class="landing-download-facts">
            <div>
              <span>Version</span>
              <strong>{{ release ? `v${release.version}` : 'Latest signed' }}</strong>
            </div>
            <div>
              <span>Download</span>
              <strong>{{ releaseSize || 'Signed APK' }}</strong>
            </div>
            <div>
              <span>Requires</span>
              <strong>Android 8+</strong>
            </div>
            <p>
              SHA-256 and the signing-certificate fingerprint are published on the
              download page.
            </p>
          </aside>
        </div>
      </div>
    </section>

    <section id="security" class="landing-section">
      <div class="landing-section-inner">
        <p class="eyebrow">Trust and control</p>
        <h2>Sideload with confidence.</h2>
        <div class="landing-trust-grid">
          <div class="landing-trust-card">
            <span class="landing-feature-icon"><LockKeyhole :size="18" /></span>
            <h3>Signed releases</h3>
            <p>Every APK is signed, checksummed, and published from the official domain with a certificate fingerprint.</p>
          </div>
          <div class="landing-trust-card">
            <span class="landing-feature-icon"><Smartphone :size="18" /></span>
            <h3>Minimal permissions</h3>
            <p>Send and receive SMS, phone/SIM access, and notifications. No inbox reading, contacts, or default-SMS role.</p>
          </div>
          <div class="landing-trust-card">
            <span class="landing-feature-icon"><Code2 :size="18" /></span>
            <h3>Open source</h3>
            <p>The gateway and platform are open. Inspect the code, verify the build, and self-host when it is ready.</p>
          </div>
        </div>
      </div>
    </section>

    <section class="landing-section landing-section-alt">
      <div class="landing-section-inner">
        <p class="eyebrow">Documentation</p>
        <h2>Answers before you ask.</h2>
        <p class="landing-section-copy">
          The docs are written for both sides of the product: a no-code getting
          started path and a precise API reference for developers.
        </p>
        <div class="landing-doc-grid">
          <router-link class="landing-doc-card" to="/docs/getting-started">
            <span class="landing-feature-icon"><BookOpen :size="18" /></span>
            <strong>Getting Started</strong>
            <span>Create an account, install the app, pair, and send a test.</span>
            <em>Read the five-minute path <ArrowRight :size="13" /></em>
          </router-link>
          <router-link class="landing-doc-card" to="/docs/android-app">
            <span class="landing-feature-icon"><Smartphone :size="18" /></span>
            <strong>Android App</strong>
            <span>Install, permissions, background behavior, updates, and removal.</span>
            <em>Open the app guide <ArrowRight :size="13" /></em>
          </router-link>
          <router-link class="landing-doc-card" to="/docs/api">
            <span class="landing-feature-icon"><Code2 :size="18" /></span>
            <strong>Public API</strong>
            <span>API keys, sending, status, errors, limits, and code examples.</span>
            <em>Read the API reference <ArrowRight :size="13" /></em>
          </router-link>
          <router-link class="landing-doc-card" to="/docs/troubleshooting">
            <span class="landing-feature-icon"><LifeBuoy :size="18" /></span>
            <strong>Troubleshooting</strong>
            <span>A symptom-by-symptom decision tree for the common blockers.</span>
            <em>Open troubleshooting <ArrowRight :size="13" /></em>
          </router-link>
        </div>
        <router-link class="landing-docs-all" to="/docs">
          Browse all documentation <ArrowRight :size="14" />
        </router-link>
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
        <p class="landing-faq-more">
          More answers in the <router-link to="/docs/faq">FAQ</router-link> and
          <router-link to="/docs/troubleshooting">troubleshooting guide</router-link>.
        </p>
      </div>
    </section>

    <section class="landing-section landing-cta">
      <div class="landing-section-inner landing-cta-inner">
        <p class="eyebrow">Ready when you are</p>
        <h2>Use your own phone as the gateway.</h2>
        <p>Create a free account, install one app, and send your first SMS in minutes.</p>
        <div class="landing-hero-actions">
          <router-link class="button primary" to="/signup">Create account</router-link>
          <router-link class="button" to="/docs/getting-started">Getting started</router-link>
        </div>
        <p class="landing-cta-fine">
          Free during beta · <router-link to="/privacy">Privacy</router-link> ·
          <router-link to="/terms">Terms</router-link>
        </p>
      </div>
    </section>
  </PublicShell>
</template>
