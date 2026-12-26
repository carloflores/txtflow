---
title: Integration recipes
description: Practical patterns for OTPs, reminders, alerts, delivery tracking, and idempotency.
---

## Pick the pattern

These recipes are starting points, not drop-in features. Each one assumes you
already have a server-side client from [Build with TxtFlow](/docs/build-with-txtflow/)
or [AI-Assisted Integration](/docs/ai-assisted-integration/).

| Pattern | Best for | Key requirement |
| --- | --- | --- |
| One-time passcodes | Login, signup, sensitive actions. | Short expiry, rate limits, and a resend path. |
| Appointment reminders | Reminders, confirmations, no-shows. | Your own scheduler; TxtFlow does not schedule. |
| Operational alerts | Internal alerts and incident notifications. | Deduplication and a volume cap. |
| Delivery tracking | Support, audit, and status pages. | Store the message ID and poll with backoff. |
| Two-way messaging | Replies from recipients. | Dashboard visibility today; automation is planned. |

## One-time passcodes

TxtFlow delivers the SMS; your application owns the code, the expiry, and the
verification step.

1. Generate a cryptographically random code on the server.
2. Store only a hash of the code, with the recipient, purpose, expiry, and attempt
   count.
3. Rate-limit per recipient and per IP before sending.
4. Send the code as a plain SMS. Do not put the code in `metadata`; metadata is
   stored with the message.
5. Expire the code after a short window, typically 5–10 minutes.
6. Limit verification attempts and invalidate the code after success.
7. Provide a resend path with its own cooldown.
8. Never reveal whether a number exists in your system through the response.

Use an idempotency key such as `otp-<user-id>-<purpose>-<request-id>`. If the send
times out, retrying with the same key returns the same message instead of sending
a second code.

Delivery is not guaranteed. Keep an alternative verification path for critical
accounts, and do not make the SMS the only way to recover an account.

## Appointment reminders

TxtFlow does not schedule messages. Use your existing job runner, cron, queue, or
workflow engine to trigger the send at the right time.

- Send 24 hours before an appointment, and optionally 1–2 hours before.
- Store the appointment time zone; do not assume the server's time zone.
- Skip the reminder if the appointment was cancelled or rescheduled.
- Use a key per appointment and reminder window, such as
  `appointment-9381-reminder-24h`. A reschedule creates a new key; a retry of the
  same reminder reuses the old one.
- Include a clear business name and a way to opt out where required.
- Respect quiet hours and local rules for messaging.

A reminder job that runs twice should not send twice. Persist the message ID or a
"reminder sent" marker before the job can run again.

## Operational alerts

Internal alerting is a good fit for low-volume SMS, but a broken service can
produce a storm of messages.

- Deduplicate by incident ID and alert rule: `incident-4821-disk-space`.
- Cap alerts per incident and per hour.
- Send only actionable alerts; route dashboards and noisy metrics elsewhere.
- Include the service, severity, and a short human-readable summary.
- Link to the incident in your own tools, not a long URL that may be split across
  SMS segments.
- Test the alert path before relying on it.

If the recipient does not acknowledge, escalating to another channel is still
your application's job. TxtFlow reports delivery, not acknowledgement.

## Delivery tracking

Poll `GET /v1/messages/{id}` with backoff and stop at a terminal state.

```text
queued ──► fetched ──► sent ──► delivered
   │           │         │
   └───────────┴─────────┴──► failed
```

- `queued`: waiting for a gateway. Keep waiting.
- `fetched`: a phone claimed it. Keep waiting.
- `sent`: handed to the radio. Keep waiting for a while.
- `delivered`: terminal and confirmed by a carrier report.
- `failed`: terminal. Inspect `failureCode` before deciding to retry.

Store the message ID next to your own business record. When a teammate asks about a
message, the ID is the fastest path to the dashboard row.

There are no webhooks yet. Do not build a webhook endpoint expecting TxtFlow to
call it.

## Two-way messaging

Inbound SMS is received by the paired Android phone and shown in the TxtFlow
dashboard with the sender, body, and timestamp. There is no public endpoint to
list inbound messages and no inbound webhook yet.

That means automated keyword replies, STOP handling, and conversation routing
must wait for a future release. Today you can read and respond to inbound
messages from the dashboard. If you build a manual support workflow around the
dashboard, link the message to your own record using the sender number and time.

## Idempotency key patterns

Use a key that represents the event, not the attempt:

| Event | Example key |
| --- | --- |
| Order ready | `order-1042-ready` |
| Appointment reminder | `appointment-9381-reminder-24h` |
| OTP request | `otp-user-77-login-9f2c` |
| Incident alert | `incident-4821-disk-space` |
| Daily report | `report-2026-12-11-ops` |

Keep the key under 64 characters. Store it with the event so a retry after a
crash, timeout, or deploy uses the same value.

## Related pages

- [Build with TxtFlow](/docs/build-with-txtflow/) — client code and error handling.
- [Public API](/docs/api/) — endpoints, fields, limits, and errors.
- [Messages](/docs/messages/) — statuses, leases, failure codes, and retries.
- [Limitations](/docs/#limitations-to-plan-for) — carrier and device
  constraints to design around.
