---
title: Public API
description: API keys, sending messages, reading status, errors, rate limits, and examples.
---

## Overview

The public API is a focused HTTP API for sending SMS and reading a message's
delivery state. It uses workspace-scoped API keys.

New to the API? Start with [Build with TxtFlow](/docs/build-with-txtflow/) for a
guided client implementation, or [AI-Assisted Integration](/docs/ai-assisted-integration/)
for a copy-ready prompt for Claude and other coding assistants.

Base URL:

```text
https://sms.example.com
```

Use the public HTTPS origin of your own instance. In the self-hosted bundle the
dashboard, API, and device protocol share one origin. If you are developing
locally with the Vite dashboard, the API is usually at `http://127.0.0.1:8000`.

## Authentication

Create a key in **Dashboard → API keys**.

```http
Authorization: Bearer tf_live_...
Content-Type: application/json
```

Keys are workspace-scoped. The raw value is shown once and stored hashed by the
server. The dashboard shows the prefix and last four characters after creation.

Available scopes:

| Scope | Permission |
| --- | --- |
| `messages:write` | Send messages. |
| `messages:read` | Read message status. |

New keys receive both scopes. Revoke a key immediately if it leaks.

## Send a message

```http
POST /v1/messages
Authorization: Bearer tf_live_...
Content-Type: application/json
Idempotency-Key: order-1042
```

```json
{
  "to": "+639171234567",
  "body": "Your order is ready for pickup.",
  "deviceId": null,
  "metadata": {
    "orderId": "1042"
  }
}
```

Fields:

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `to` | string | Yes | Destination number. E.164 recommended. |
| `body` | string | Yes | 1–4096 characters. Long messages are split by Android. |
| `deviceId` | UUID | No | Assign to a specific gateway. Omit for any available gateway. |
| `metadata` | object | No | Stored with the message for your own use. |

Response `201 Created` (or `200 OK` when an idempotency key was replayed):

```json
{
  "id": "cff7636f-7ca3-4c46-b110-c40c25da229c",
  "direction": "outbound",
  "status": "queued",
  "phoneNumber": "+639171234567",
  "body": "Your order is ready for pickup.",
  "deviceId": null,
  "deviceName": null,
  "failureCode": null,
  "errorMessage": null,
  "attempts": 0,
  "occurredAt": "2026-12-11T05:05:00+00:00",
  "queuedAt": "2026-12-11T05:05:00+00:00",
  "sentAt": null,
  "deliveredAt": null,
  "failedAt": null,
  "createdAt": "2026-12-11T05:05:00+00:00",
  "updatedAt": "2026-12-11T05:05:00+00:00",
  "retryOfId": null,
  "metadata": {
    "source": "api",
    "orderId": "1042"
  }
}
```

The response returns immediately. A queued message waits for a gateway.

### Idempotency

Send an `Idempotency-Key` header with a stable value per logical send:

```http
Idempotency-Key: order-1042
```

If the same key is used again for the same workspace, the API returns the
existing message with `200 OK` instead of creating a duplicate. Use a new key
when you intentionally want a new message.

Idempotency keys are limited to 64 characters. They are stored with the message.

## Read a message

```http
GET /v1/messages/{messageId}
Authorization: Bearer tf_live_...
```

The response is the same message object. Poll this endpoint to follow
`queued → fetched → sent → delivered/failed`.

The status values are:

| Status | Meaning |
| --- | --- |
| `queued` | Waiting for a gateway. |
| `fetched` | Claimed by a phone; expected to send. |
| `sent` | Handed to the radio. |
| `delivered` | Carrier confirmed delivery. |
| `failed` | Terminal failure. Inspect `failureCode` and `errorMessage`. |

Read [Messages](/docs/messages/) for the at-most-once delivery contract, failure
codes, and retry behavior.

## Rate limits

The default limit is **60 requests per minute per API key**. It is configurable
on the server.

When the limit is exceeded, the response is `429 Too Many Requests` with a
`Retry-After` header. Back off and retry after the indicated number of seconds.

Carrier and Android SMS limits apply separately from the API limit.

## Errors

Errors use a consistent envelope:

```json
{
  "error": {
    "code": "unauthorized",
    "message": "API key authentication failed."
  }
}
```

Common status codes:

| Status | Meaning |
| --- | --- |
| `400` | Invalid request, number, body, or idempotency key. |
| `401` | Missing, invalid, or revoked API key. |
| `403` | The key lacks the required scope. |
| `404` | Message not found in this workspace. |
| `409` | Invalid state transition. |
| `422` | Request validation failed (FastAPI validation detail). |
| `429` | Rate limit exceeded. |
| `500` | Unexpected server error. |

Do not retry a `400`, `403`, or `404` without changing the request. A `429` or
`5xx` can be retried with backoff; use the idempotency key so a retry cannot
create a duplicate.

## Examples

### curl

```bash
curl -X POST https://sms.example.com/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: order-1042" \
  -d '{
    "to": "+639171234567",
    "body": "Your order is ready for pickup.",
    "metadata": {"orderId": "1042"}
  }'
```

### JavaScript

```js
const response = await fetch('https://sms.example.com/v1/messages', {
  method: 'POST',
  headers: {
    Authorization: `Bearer ${process.env.TXTFLOW_API_KEY}`,
    'Content-Type': 'application/json',
    'Idempotency-Key': 'order-1042',
  },
  body: JSON.stringify({
    to: '+639171234567',
    body: 'Your order is ready for pickup.',
  }),
})

if (!response.ok) {
  throw new Error(`TxtFlow ${response.status}: ${await response.text()}`)
}

const message = await response.json()
console.log(message.id, message.status)
```

### Python

```python
import os
import httpx

response = httpx.post(
    "https://sms.example.com/v1/messages",
    headers={
        "Authorization": f"Bearer {os.environ['TXTFLOW_API_KEY']}",
        "Idempotency-Key": "order-1042",
    },
    json={"to": "+639171234567", "body": "Your order is ready for pickup."},
    timeout=15,
)
response.raise_for_status()
print(response.json()["id"], response.json()["status"])
```

## What is not in the public API yet

- Listing messages.
- Contacts, groups, and templates.
- Scheduled sends.
- Webhooks.
- Usage endpoints.
- API key management over the API (use the dashboard).

The device protocol is separate and documented at
[Device Protocol](/docs/device-protocol/).

## Security notes

- Store API keys in a secret manager, not in source control.
- Use a different key per service or environment.
- Revoke keys you no longer use.
- Never send API keys from a browser to the public API; use a server-side proxy.
- Use HTTPS. Terminate TLS at the reverse proxy; the self-hosting bundle uses Caddy.

## Related pages

- [Build with TxtFlow](/docs/build-with-txtflow/)
- [AI-Assisted Integration](/docs/ai-assisted-integration/)
- [Integration Recipes](/docs/integration-recipes/)
- [Messages](/docs/messages/)
- [Device Protocol](/docs/device-protocol/)
- [Security](/docs/security/)
- [Troubleshooting](/docs/troubleshooting/)
