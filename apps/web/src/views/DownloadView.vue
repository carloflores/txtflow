<script setup lang="ts">
import PublicShell from '../components/PublicShell.vue'
</script>

<template>
  <PublicShell>
    <section class="docs-section">
      <p class="eyebrow">Android gateway</p>
      <h1>Install TxtFlow Gateway</h1>
      <p>
        TxtFlow is distributed as a signed APK. The gateway works end-to-end against
        the platform; this page will host the first signed beta build, with checksums
        and update notes. One app serves every account and self-hosted instance.
      </p>

      <div class="download-status" style="margin-top: 24px">
        <div>
          <strong>Current status: signed release packaging in progress.</strong>
          <p style="margin: 0">
            Pairing, configuration sync, inbound SMS, outbound send, and native
            sent/delivered reporting are working in development. The signed APK,
            checksum, update manifest, and Play Protect guide are the next milestone.
            No old debug APKs are offered here.
          </p>
        </div>
      </div>

      <h2>What installation will look like</h2>
      <ol>
        <li>Create an account and open <strong>Connect phone</strong> in the dashboard.</li>
        <li>Download the signed APK to your Android phone.</li>
        <li>Allow installs from your browser or Files app when Android asks.</li>
        <li>If Play Protect warns, verify the checksum and choose “Install anyway”.</li>
        <li>Scan the pairing QR, or enter the short code shown on the same phone.</li>
        <li>Grant SMS and notification permissions, then send a test.</li>
      </ol>

      <h2>Why direct APK?</h2>
      <p>
        Google Play restricts apps that send SMS outside the default messaging role.
        TxtFlow does not replace your messaging app, so it is distributed directly.
        Every release will be signed, checksummed, and published from the official
        domain. The gateway source is open so the build can be inspected.
      </p>

      <h2>Play Protect</h2>
      <p>
        Android may warn that it has not seen this app before. Verify the APK against
        the published SHA-256 and signing certificate fingerprint before installing.
        The release page will include both, along with the changelog.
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
