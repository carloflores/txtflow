# Architecture

## The problem with the prototype

The original TxtFlow app required each user to configure an API URL, a gateway
token, custom headers, a webhook URL, and a polling interval. It also kept a local
message database and a full messaging UI, which duplicated the server's data and
created split-brain behavior. There was no way to support users without walking
them through developer settings, and no single binary could serve everyone.

## The platform shape

```text
Android gateway (Flutter)
   │  device/v1: pair, heartbeat, config, messages, status, inbound, logs, commands
   ▼
FastAPI control plane ─────── Web dashboard (Vue, responsive/PWA)
   │                              │
   ├── Postgres (users, workspaces, devices, messages, contacts, usage)
   ├── Redis (rate limits, queues, cache)          [planned]
   ├── Worker (webhooks, schedules, cleanup, FCM)  [planned]
   ├── S3/R2 (documents)                            [planned]
   └── Public API v1 ─────── Developer apps, curl, SDKs
```

The system is a **modular monolith plus one worker**, not microservices. The same
codebase can run as a free hosted service or a self-hosted instance.

## Roles

- **Web:** control plane and source of truth. Onboarding, devices, messages,
  contacts, templates, schedules, automations, API keys, webhooks, logs, docs.
- **Android gateway:** thin runtime. Pairs once, fetches configuration, sends and
  receives SMS, reports status, uploads diagnostics. No per-user configuration.
- **API:** shared domain logic for the web, the gateway, and public developers.

## Why one binary works for every user

Pairing is the configuration boundary. The QR code carries the platform URL and a
short-lived, one-time pairing code. The app exchanges the code for a per-device
token, stores it in secure storage, and fetches its configuration. A self-hosted
instance simply puts its URL in the QR; no app rebuild is needed.

## Tenancy

A `User` belongs to one or more `Workspace`s through `Membership`s. Every signup
creates a personal workspace and an owner membership. All tenant-owned rows carry
`workspace_id`. A request's active workspace is resolved from `X-Workspace-Id` or
the personal workspace by default. Cross-workspace access is a 404, not a leak.

## Authentication

- **Web sessions:** HTTP-only session cookie, hashed session token stored in the
  database, double-submit CSRF cookie/header for unsafe methods.
- **Passwords:** Argon2id.
- **Email tokens:** one-time, hashed at rest, short-lived, single purpose.
- **Device tokens:** per-device bearer tokens, hashed at rest, revocable. The app
  stores the raw token in Android secure storage. [WP2]
- **API keys:** workspace-scoped, prefixed, hashed at rest, revocable. [WP6]

## Device protocol (v1, implemented)

- `POST /device/v1/pair` — pairing code + device info → device token.
- `GET /device/v1/config` — server-controlled configuration and version.
- `POST /device/v1/heartbeat` — status, battery, network, app version, SIMs,
  permissions; returns the current config.
- `GET /device/v1/messages` — lease-based claim of queued messages.
- `POST /device/v1/messages/{id}/status` — idempotent sent/delivered/failed.
- `POST /device/v1/inbound` — received SMS, deduplicated.

The gateway app stores status events from the native `SmsManager` callbacks in a
shared-preferences outbox and the Dart poll reports them. Inbound posts and status
posts are retried until the server accepts them or the event is invalid.

Planned: `POST /device/v1/logs` and `GET /device/v1/commands` for remote
diagnostics and pause/resume/test actions.

## Delivery semantics

At-most-once dispatch, at-least-once reporting:

- A device claims a message with a lease. A message is sticks to the first device
  that claims it.
- If the lease expires without a result, the message becomes a visible
  `failed/lease_expired`; it is never silently re-sent.
- Confirmed “never sent” failures can be retried. Ambiguous failures require a
  manual retry, which creates a new message row.
- Inbound messages and status reports are idempotent and retried until acked.

## API and contracts

- Dashboard API: `/api/*`, session auth.
- Device protocol: `/device/v1/*`, device token auth.
- Public API: `/v1/*`, API key auth.
- OpenAPI is the shared contract for the web, docs, and SDKs.
- Cursor pagination; consistent error envelope; idempotency keys.

## Deployment

Development uses Postgres 16 in Docker and a local API process. Production will
run the API and a worker as separate containers with managed Postgres, Redis, and
object storage. The self-hosted bundle will be a Docker Compose stack with Caddy.

## Open source

The platform server is AGPL-3.0; the gateway and contracts are Apache-2.0; docs are
CC BY 4.0. This keeps the hosted service open while making the Android app easy to
inspect and reuse.
