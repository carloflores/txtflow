---
title: Build with TxtFlow
description: A guided path from API key to your first send, status tracking, and production checks.
---

## What you are building

TxtFlow has a small HTTP API. A typical integration is one server-side function
that sends an SMS and, optionally, a small poller that follows the message until
it reaches a final status.

```text
Your server ── POST /v1/messages ──► TxtFlow API
                                         │
                                         ▼
                                 Paired Android phone
                                         │
                                         ▼
                                   Recipient's phone
```

The API accepts the message immediately. A paired Android phone claims it,
sends it through its own SIM, and reports the result. Your server never talks to
a carrier directly.

> Keep the API key on the server. Never call the TxtFlow API from a browser,
> mobile app bundle, or public client. If your frontend needs to send SMS, call
> your own backend and let it call TxtFlow.

## Before you write code

You need four things:

1. An account and workspace on your TxtFlow instance.
2. A paired Android gateway that is online and allowed to run in the background.
3. An API key from **Dashboard → API keys**. New keys have `messages:write` and
   `messages:read` scopes.
4. A server-side runtime that can make outbound HTTPS requests.

If the gateway is not paired yet, follow [Getting Started](/docs/getting-started/)
first. The API will queue messages without a gateway, but nothing is sent until a
phone claims the work.

## 1. Configure the environment

Store both values as server-side secrets:

```bash
TXTFLOW_BASE_URL=https://sms.example.com
TXTFLOW_API_KEY=tf_live_...
```

Use a different key per environment or service, and add the variable names to
your `.env.example` without real values. The base URL is the deployment you use;
the examples in these docs use `https://sms.example.com`.

## 2. Add a small API client

Keep the integration in one server module. This TypeScript example uses the
built-in `fetch` API and no extra dependencies.

```ts
type SendSmsInput = {
  to: string
  body: string
  idempotencyKey: string
  metadata?: Record<string, string>
}

type MessageStatus = 'queued' | 'fetched' | 'sent' | 'delivered' | 'failed'

type Message = {
  id: string
  status: MessageStatus
  failureCode: string | null
  errorMessage: string | null
}

function config() {
  const baseUrl = process.env.TXTFLOW_BASE_URL
  const apiKey = process.env.TXTFLOW_API_KEY

  if (!baseUrl || !apiKey) {
    throw new Error('TXTFLOW_BASE_URL and TXTFLOW_API_KEY are required')
  }

  return { baseUrl, apiKey }
}

export async function sendSms(input: SendSmsInput): Promise<Message> {
  const { baseUrl, apiKey } = config()

  const response = await fetch(`${baseUrl}/v1/messages`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${apiKey}`,
      'Content-Type': 'application/json',
      'Idempotency-Key': input.idempotencyKey,
    },
    body: JSON.stringify({
      to: input.to,
      body: input.body,
      metadata: input.metadata,
    }),
    signal: AbortSignal.timeout(15_000),
  })

  if (!response.ok) {
    throw new Error(`TxtFlow ${response.status}: ${await response.text()}`)
  }

  return response.json() as Promise<Message>
}
```

The idempotency key is not optional in practice. Use a stable value such as
`order-1042-ready` or `appointment-9381-reminder-24h`. If a request times out or
returns a `5xx`, retry with the **same** key. TxtFlow returns the existing message
instead of sending a duplicate. Keys are limited to 64 characters.

## 3. Send your first message

```ts
const message = await sendSms({
  to: '+639171234567',
  body: 'Your order is ready for pickup.',
  idempotencyKey: `order-${order.id}-ready`,
  metadata: { orderId: String(order.id), source: 'checkout' },
})

console.log(message.id, message.status)
```

At this point the status is normally `queued`. The dashboard shows the same
message, and the gateway claims it when it next polls.

Use E.164 numbers where possible. The API removes spaces and punctuation and
keeps a leading `+`, but storing clean E.164 values avoids ambiguity.

## 4. Follow delivery status

TxtFlow does not have webhooks yet. Poll the message by ID when you need a final
status:

```ts
export async function getMessage(messageId: string): Promise<Message> {
  const { baseUrl, apiKey } = config()

  const response = await fetch(`${baseUrl}/v1/messages/${messageId}`, {
    headers: { Authorization: `Bearer ${apiKey}` },
    signal: AbortSignal.timeout(15_000),
  })

  if (!response.ok) {
    throw new Error(`TxtFlow ${response.status}: ${await response.text()}`)
  }

  return response.json() as Promise<Message>
}
```

Poll with backoff and stop when the status is terminal:

| Status | What it means | Keep polling? |
| --- | --- | --- |
| `queued` | Waiting for a gateway. | Yes. |
| `fetched` | A phone claimed it and is expected to send it. | Yes. |
| `sent` | Android handed the SMS to the radio. | Yes, for a while. |
| `delivered` | The carrier confirmed delivery. | No. |
| `failed` | Terminal failure. Inspect `failureCode`. | No. |

`sent` is not proof of receipt. Delivery reports are optional and some carriers
never provide them. Do not make a critical workflow depend on `delivered` unless
you have tested the destination carrier.

A reasonable starting poll is every 5 seconds for the first minute, then every
30 seconds for a few minutes. Stop early on `delivered` or `failed`. For
high-volume integrations, use a queue with delayed jobs rather than a busy loop.

## 5. Handle errors correctly

| Response | What to do |
| --- | --- |
| `400` | Fix the request. Check the number and body. |
| `401` | The key is missing, invalid, or revoked. |
| `403` | The key lacks a required scope. |
| `404` | The message is not in this workspace. |
| `422` | Request validation failed; inspect the response detail. |
| `429` | Back off for `Retry-After` seconds, then retry. |
| `5xx` | Retry with the same idempotency key and exponential backoff. |

Do not retry `400`, `403`, or `404` unchanged. For timeouts, assume the server
may have accepted the request and retry with the same idempotency key.

The default API limit is **60 requests per minute per API key**. Carrier limits
and Android SMS limits apply separately. See [Public API](/docs/api/) for the full
contract.

## 6. Test without spamming a real phone

- Point `TXTFLOW_BASE_URL` at your development deployment.
- Use a test phone you control as the recipient.
- Mock `fetch` in unit tests so CI never sends a real SMS.
- Test a successful send, a `400`, a `401`, a `429`, and a timeout.
- Confirm that repeating the same idempotency key does not create a second
  message.
- Confirm that `delivered` is recorded only when a carrier report arrives.

## Production checklist

- [ ] The API key lives in a secret manager, never in client code or Git.
- [ ] Each environment and service uses its own key.
- [ ] `TXTFLOW_BASE_URL` and `TXTFLOW_API_KEY` are documented in `.env.example`.
- [ ] Requests have a timeout.
- [ ] Idempotency keys are stable and stored with the logical event.
- [ ] Message bodies and API keys are not written to logs.
- [ ] Numbers are validated and stored in E.164.
- [ ] Recipients have consented and can opt out where required.
- [ ] You treat `sent` as pending, not delivered.
- [ ] You have a fallback path for failed or delayed messages.

## Next steps

- [AI-Assisted Integration](/docs/ai-assisted-integration/) — give Claude or
  another coding assistant the exact contract and guardrails.
- [Integration Recipes](/docs/integration-recipes/) — OTPs, reminders, alerts, and
  status polling patterns.
- [Public API](/docs/api/) — the complete endpoint reference.
- [Messages](/docs/messages/) — at-most-once delivery, failure codes, and retries.
