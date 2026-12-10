<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import PublicShell from '../components/PublicShell.vue'

type Release = {
  version: string
  build: number
  downloadUrl: string
  sha256: string
  certificateSha256: string
  sizeBytes: number
  publishedAt: string
  minSupportedVersion: string
  changelog: string[]
}

const release = ref<Release | null>(null)
const loading = ref(true)

const formattedSize = computed(() => {
  if (!release.value) return ''
  return `${(release.value.sizeBytes / (1024 * 1024)).toFixed(1)} MB`
})

const formattedDate = computed(() => {
  if (!release.value) return ''
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(
    new Date(release.value.publishedAt),
  )
})

onMounted(async () => {
  try {
    const response = await fetch('/releases/android.json', { cache: 'no-store' })
    if (response.ok) {
      release.value = (await response.json()) as Release
    }
  } catch {
    release.value = null
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <PublicShell>
    <section class="docs-section">
      <p class="eyebrow">Android gateway</p>
      <h1>Install TxtFlow Gateway</h1>
      <p>
        TxtFlow is distributed as a signed APK. One app serves every account and
        self-hosted instance. Pairing is a QR code or a short code; everything after
        that is controlled from the web dashboard.
      </p>

      <div v-if="loading" class="crm-card" style="margin-top: 24px">
        <p class="crm-empty">Checking the latest release...</p>
      </div>

      <div v-else-if="release" class="release-card">
        <div class="release-head">
          <div>
            <p class="crm-section-kicker">Latest release</p>
            <h2>TxtFlow Gateway v{{ release.version }}</h2>
            <p class="crm-copy-muted">
              Published {{ formattedDate }} · {{ formattedSize }} · Android 8+
            </p>
          </div>
          <a class="button primary" :href="release.downloadUrl" download>
            Download APK
          </a>
        </div>

        <div class="release-checks">
          <div>
            <span>SHA-256</span>
            <code>{{ release.sha256 }}</code>
          </div>
          <div>
            <span>Signing certificate SHA-256</span>
            <code>{{ release.certificateSha256 }}</code>
          </div>
        </div>

        <div class="release-changelog">
          <strong>What's new</strong>
          <ul>
            <li v-for="item in release.changelog" :key="item">{{ item }}</li>
          </ul>
        </div>
      </div>

      <div v-else class="download-status" style="margin-top: 24px">
        <div>
          <strong>No signed release is published yet.</strong>
          <p style="margin: 0">
            The gateway is working in development. Produce a signed APK with
            <code>scripts/release_apk.sh</code> to populate this page.
          </p>
        </div>
      </div>

      <h2>What installation looks like</h2>
      <ol>
        <li>Create an account and open <strong>Connect phone</strong> in the dashboard.</li>
        <li>Download the signed APK to your Android phone.</li>
        <li>Allow installs from your browser or Files app when Android asks.</li>
        <li>If Play Protect warns, verify the checksum and choose “Install anyway”.</li>
        <li>Scan the pairing QR, or enter the short code shown on the same phone.</li>
        <li>Grant SMS and notification permissions, then send a test.</li>
      </ol>

      <h2>Verify your download</h2>
      <p>
        Compare the APK’s SHA-256 with the checksum above. The signing certificate
        fingerprint should match the value on this page.
      </p>
      <pre class="code-block"><code>shasum -a 256 TxtFlow-Gateway-{{ release?.version || 'x.y.z' }}.apk
apksigner verify --print-certs TxtFlow-Gateway-{{ release?.version || 'x.y.z' }}.apk</code></pre>

      <h2>Why direct APK?</h2>
      <p>
        Google Play restricts apps that send SMS outside the default messaging role.
        TxtFlow does not replace your messaging app, so it is distributed directly.
        Every release is signed, checksummed, and published from the official domain.
        The gateway source is open so the build can be inspected.
      </p>

      <h2>Play Protect</h2>
      <p>
        Android may warn that it has not seen this app before. Verify the APK against
        the published SHA-256 and signing certificate before installing. If the install
        is blocked, follow the on-screen “Install anyway” path or temporarily allow
        installs from your browser.
      </p>

      <h2>Requirements</h2>
      <ul>
        <li>Android 8 or newer.</li>
        <li>An active SIM that can send and receive SMS.</li>
        <li>Internet access for the gateway connection.</li>
        <li>Your normal messaging app can stay installed.</li>
      </ul>
    </section>
  </PublicShell>
</template>
