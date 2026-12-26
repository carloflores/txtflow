---
title: Provider integration (TxtFlow Gateway)
description: Connect TxtFlow Gateway to your own app with a QR pairing code and a small runtime API.
---

## Who this is for

This guide is for an application such as VetOps that owns its own message queue,
users, and SMS workflow and wants TxtFlow Gateway to act as the phone-side SMS
gateway.

```text
VetOps               TxtFlow Gateway               Recipient
  │                        │                          │
  │ 1. Show pairing QR     │                          │
  │◄──── scan QR ──────────┤                          │
  │◄──── POST /pair ───────┤                          │
  ├──── manifest ─────────►│                          │
  │                        │ 2. GET /messages         │
  │──── queued SMS ───────►│──── send via SIM ───────►│
  │◄──── POST /inbound ────┤◄──── received SMS ───────┤
  │◄──── POST /status ─────┤                          │
```

VetOps is the **provider**: it hosts the APIs TxtFlow Gateway calls. The gateway is the
gateway: it sends and receives SMS using the phone's SIM. No TxtFlow account or
platform instance is required for this mode.

This is separate from the [TxtFlow platform device protocol](/docs/device-protocol/)
used by TxtFlow Gateway against a TxtFlow control plane.

## Pairing flow

1. In your authenticated app UI, the user starts "Connect a phone".
2. Your server creates a random, single-use pairing code (for example 24 random
   bytes, base64url encoded) and stores its hash, tenant/user scope, and expiry.
3. Your app encodes the pairing URI into a QR code.
4. The user opens **TxtFlow Gateway**, taps **Scan pairing QR**, and scans it.
5. The gateway confirms the provider host, then exchanges the code at
   `POST {server}/txtflow/v1/pair`.
6. The gateway stores the returned manifest securely, replaces the previous
   connection, and starts using the provider runtime APIs.

Only one provider connection is active at a time. Device settings such as the
selected SIM, notifications, and theme are not changed.

### QR payload

```text
txtflow://connect/v1?server=https%3A%2F%2Fapi.vetops.example&code=8nV2...
```

| Part | Rule |
| --- | --- |
| Scheme, host, path | Must be exactly `txtflow://connect/v1`. |
| `server` | URL-encoded base URL of your provider. HTTPS is required. No userinfo, query string, or fragment. A path prefix is allowed. |
| `code` | Opaque, single-use pairing code. No whitespace. Keep it short-lived, for example 10 minutes. |

Release builds reject plain HTTP. Debug builds accept HTTP only for loopback
hosts (`localhost`, `127.0.0.1`, `::1`, and `10.0.2.2` for the Android emulator).
Never put long-lived API keys or device tokens in the QR code.

The gateway calls `{server}/txtflow/v1/pair`, with any path prefix preserved. For
example `https://api.vetops.example/base` pairs at
`https://api.vetops.example/base/txtflow/v1/pair`.

## Pairing exchange

```http
POST {server}/txtflow/v1/pair
Content-Type: application/json
```

```json
{
  "protocolVersion": 1,
  "code": "8nV2...",
  "device": {
    "id": "a1b2c3d4e5f6g7h8",
    "name": "Front desk phone",
    "platform": "android",
    "appVersion": "1.4.0",
    "manufacturer": "Google",
    "model": "Pixel 8",
    "androidVersion": "16"
  }
}
```

Validate the code atomically so only one exchange can succeed. Return `200` or
`201` with a connection manifest:

```json
{
  "protocolVersion": 1,
  "connectionId": "conn_7f3c2a91",
  "provider": {
    "id": "vetops",
    "name": "VetOps"
  },
  "gateway": {
    "url": "https://api.vetops.example/txtflow/v1/gateway/conn_7f3c2a91",
    "headers": {
      "Authorization": "Bearer tfg_device_secret"
    }
  },
  "webhook": {
    "url": "https://api.vetops.example/txtflow/v1/webhook/conn_7f3c2a91",
    "headers": {
      "Authorization": "Bearer tfw_webhook_secret"
    }
  },
  "settings": {
    "pollingIntervalMinutes": 5,
    "whitelist": []
  },
  "capabilities": ["healthCheck", "heartbeat"]
}
```

### Manifest reference

| Field | Required | Meaning |
| --- | --- | --- |
| `protocolVersion` | Yes | Must be `1`. |
| `connectionId` | Yes | Your identifier for this paired device. Show it in your UI. |
| `provider.id` / `provider.name` | Yes | Stable lowercase id and display name. The gateway shows the name as the connection name. |
| `gateway.url` | Yes | Base URL for runtime endpoints. May be a different host or path from the pairing server. Must be HTTPS. |
| `gateway.headers` | No | Auth headers sent with every gateway request. The gateway stores them securely. |
| `webhook.url` | No | Optional event receiver. If omitted, the gateway does not send webhooks. |
| `webhook.headers` | No | Auth headers sent with webhook requests. |
| `settings.pollingIntervalMinutes` | No | Background poll interval, integer from `5` to `1440`. Defaults to `5` when omitted. |
| `settings.whitelist` | No | Optional list of allowed sender numbers. Omitted or empty means no restriction. |
| `capabilities` | No | Optional APIs supported by your provider. Unknown names are ignored. |

Supported capabilities:

- `healthCheck` — App may call `GET /health-check`.
- `heartbeat` — App may call `POST /heartbeat`.

The manifest replaces provider-owned settings as a set. If the new manifest has no
webhook, headers, or whitelist, the gateway clears the previous provider's values so
one provider's credentials are never sent to another.

### Header rules

Header names may contain only letters, numbers, and hyphens, up to 20 headers.
Values must be non-empty and cannot contain CR/LF. The gateway manages these headers
itself, so manifests may not override them:

```text
Host, Content-Type, Content-Length, Connection, Transfer-Encoding,
User-Agent, X-Device-Id, X-TxtFlow-Event
```

Use a distinct, revocable token per paired device. Store only a hash server-side.

### Error responses

Return JSON with a short, safe message:

```json
{
  "error": "code_expired",
  "message": "This pairing code has already been used or has expired."
}
```

| Status | Meaning |
| --- | --- |
| `400` | Missing or invalid request or code. |
| `401` / `403` | Code rejected. |
| `404` | Pairing is not supported at this base URL. |
| `409` / `410` | Code was already used or has expired. |
| `429` | Too many pairing attempts. |
| `5xx` | Temporary provider failure. The gateway asks the user to try again. |

The code is consumed when the exchange succeeds. If the user cancels the review
dialog after exchange, let unused connections expire and revoke them later from
your UI.

## Runtime API

All runtime requests use the `gateway.url` and `gateway.headers` from the
manifest. The gateway also sends `X-Device-Id` and `Content-Type: application/json`.
Treat `401` or `403` as revocation.

### Required endpoints

#### `GET /messages`

Return queued outbound messages as a JSON array:

```json
[
  {
    "id": "msg_1",
    "address": "+639171234567",
    "body": "Your appointment is confirmed."
  }
]
```

The gateway polls this endpoint and sends each returned message through the phone's
SIM. Return only messages that are ready to send. A message must not be returned
again after it has been handed to a device; use a lease or in-flight state so an
expired poll does not send the same SMS twice.

#### `POST /inbound`

Report a received SMS:

```json
{
  "id": "inbound_1",
  "from": "+639171234567",
  "body": "Confirmed",
  "receivedAt": "2026-12-22T10:00:00.000Z"
}
```

`id` is generated by the gateway for deduplication. Treat it as an idempotency key and
return any `2xx` for a duplicate. `receivedAt` is UTC ISO-8601.

#### `POST /message/status`

Report the result of an outbound message:

```json
{
  "id": "msg_1",
  "status": "delivered"
}
```

| Status | Meaning |
| --- | --- |
| `sent` | The phone handed the SMS to the carrier. |
| `delivered` | The carrier confirmed delivery. |
| `failed` | Sending failed; `errorMessage` may be present. |

The endpoint is idempotent. A status can arrive more than once during retries;
apply the newest state without duplicating side effects. Return `200` or another
`2xx` once recorded.

### Optional endpoints

Only called when advertised in `capabilities`:

- `GET /health-check` (`healthCheck`) — return `200` when the gateway can serve
  requests. If not advertised, the gateway treats a successful pairing and polling as
  connectivity and does not call this endpoint.
- `POST /heartbeat` (`heartbeat`) — receives the same device fields used by the
  legacy gateway heartbeat: `serviceRunning`, `isOnline`, `lastPollAt`,
  `phoneNumber`, `pollingIntervalMinutes`, `selectedSimId`, `selectedSimLabel`,
  `appVersion`, `deviceInfo`, and `platform`. Return `2xx`.

Provider v1 connections do **not** call TxtFlow CRM endpoints such as `/contacts`,
`/events`, `/cron/clean`, or legacy `PATCH /message`.

### Optional webhook events

If the manifest includes `webhook.url`, the gateway posts a best-effort event envelope
with `Content-Type`, `User-Agent`, `X-TxtFlow-Event`, and the manifest's webhook
headers:

```json
{
  "id": "1796936704405000-a1b2c3d4",
  "type": "message.received",
  "occurredAt": "2026-12-22T10:00:00.000Z",
  "description": "Received SMS from +639171234567",
  "device": { "id": "a1b2c3d4e5f6g7h8" },
  "message": {
    "id": "inbound_1",
    "direction": "inbound",
    "status": "received",
    "phoneNumber": "+639171234567",
    "body": "Confirmed",
    "occurredAt": "2026-12-22T10:00:00.000Z"
  },
  "metadata": {}
}
```

Common event types include `message.received`, `message.sent`,
`message.delivered`, `message.failed`, `service.started`, and `service.stopped`.
Webhook delivery is a single attempt without retries. Use `POST /inbound` and
`POST /message/status` as the authoritative records, not the webhook.

## Revocation and reconnect

When a gateway request returns `401` or `403`, TxtFlow Gateway:

- Stops polling and heartbeat requests.
- Shows the unauthorized connection warning on the gateway screen.
- Keeps the stored connection until the user unpairs or scans a new pairing QR.

Generate a new pairing QR and scan it to reconnect. The user can also choose
**Unpair this phone** from the gateway menu, which clears the provider's runtime
settings locally.
Revoking the device token in your own UI is still required to disable it
server-side.

## Security checklist

- Create pairing codes only from an authenticated provider action.
- Use at least 128 bits of randomness, a 5–10 minute TTL, single-use exchange
  semantics, and rate limiting.
- Exchange codes over HTTPS. Return credentials only from the exchange response.
- Use separate revocable tokens for gateway and webhook calls.
- Never log pairing codes, device tokens, webhook tokens, or authorization
  headers.
- Validate `gateway.url` and `webhook.url`; do not reflect arbitrary user input
  into them.
- Treat inbound message bodies and sender numbers as sensitive data.

## Reference implementation

A minimal runnable provider lives in the TxtFlow platform repository at
`apps/gateway/examples/provider_minimal/`. It implements pairing, message pull,
inbound, status, health check, heartbeat, webhook, and a demo page that renders a
pairing QR.

```bash
cd apps/gateway/examples/provider_minimal
npm install
npm start
```

For local testing, see its README for emulator and `adb reverse` setup. The JSON
Schema for the pairing request and manifest is available at
[`/schemas/txtflow-connect-v1.schema.json`](/schemas/txtflow-connect-v1.schema.json).
