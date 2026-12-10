<script setup lang="ts">
import PublicShell from '../components/PublicShell.vue'
</script>

<template>
  <PublicShell>
    <section class="docs-section">
      <p class="eyebrow">Documentation</p>
      <h1>Get started with TxtFlow</h1>
      <p>
        TxtFlow turns an Android phone into an SMS gateway and gives you a web
        control plane. This page is the short version while the full docs site is
        being built.
      </p>

      <h2>1. Create an account</h2>
      <p>
        <router-link class="inline-link" to="/signup">Sign up</router-link> and you
        get a personal workspace. No gateway URL, token, or header configuration is
        needed in the app.
      </p>

      <h2>2. Connect a phone</h2>
      <p>
        Open <strong>Connect phone</strong> in the dashboard. Install the Android
        gateway, then scan the QR code or enter the short pairing code. The app
        exchanges it for a device token and fetches its configuration.
      </p>

      <h2>3. Send a message</h2>
      <p>
        From <strong>Messages</strong>, choose a phone number, write the body, and
        send. The gateway claims the message, sends it from your SIM, and reports the
        result back to the dashboard.
      </p>

      <h2>Send with the API</h2>
      <p>
        Create an API key in the dashboard, then:
      </p>
      <pre class="code-block"><code>curl -X POST https://your-txtflow.example/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: order-1042" \
  -d '{
    "to": "+639171234567",
    "body": "Your order is ready for pickup."
  }'</code></pre>
      <p>The response includes the message ID and queued status.</p>

      <h2>Delivery semantics</h2>
      <p>
        TxtFlow uses at-most-once dispatch. A message is claimed by one gateway with a
        lease. If the gateway does not report a result before the lease expires, the
        message becomes a visible <code>failed/lease_expired</code>; it is never
        silently sent twice. Retry creates a new message.
      </p>

      <h2>Current API surface</h2>
      <pre class="code-block"><code>POST   /api/auth/signup, /login, /logout
GET    /api/auth/me
GET    /api/workspace
POST   /api/devices/pairing-codes
GET    /api/devices
PATCH  /api/devices/{id}
DELETE /api/devices/{id}
POST   /device/v1/pair
GET    /device/v1/config
POST   /device/v1/heartbeat
GET    /device/v1/messages
POST   /device/v1/messages/{id}/status
POST   /device/v1/inbound
POST   /api/messages
GET    /api/messages
POST   /api/api-keys
POST   /v1/messages
GET    /v1/messages/{id}</code></pre>

      <h2>Help</h2>
      <p>
        The full user and API documentation will ship with the first beta. For now,
        the dashboard is the source of truth for devices and delivery status.
      </p>
    </section>
  </PublicShell>
</template>
