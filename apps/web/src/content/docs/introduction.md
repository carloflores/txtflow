## What TxtFlow is

TxtFlow turns an Android phone into an SMS gateway that you control from the web.

You install one Android app on a phone with a SIM card. The app pairs to your
TxtFlow workspace, receives configuration from the server, sends queued SMS
through the phone's own SIM, and forwards incoming SMS back to the platform. The
web dashboard is where you create messages, manage devices, and see delivery
status.

```text
Web dashboard / Public API
          │
          ▼
   TxtFlow control plane  ──  Postgres, queues, device auth
          │
          ▼
   Android gateway app  ──  Phone + SIM + SmsManager
```

There is no per-user app build. One APK serves every account. Pairing is the only
setup step that happens on the phone.

## Who it is for

TxtFlow is built for two audiences with the same platform underneath:

**Operations teams and non-technical users** who need appointment reminders,
order updates, alerts, or simple two-way SMS without setting up a Twilio-style
provider. The dashboard is the product; the app is just the gateway.

**Developers** who want a small HTTP API for sending SMS through their own SIM
and reading delivery status. Use API keys, idempotency keys, and the device
protocol if you want to build your own gateway client.

## The pieces

| Piece | What it does |
| --- | --- |
| **Android app** | Pairs once, syncs configuration, sends and receives SMS, reports status, uploads device metadata. |
| **Web dashboard** | Accounts, onboarding, devices, messages, API keys, delivery status, and support context. |
| **Control plane API** | Auth, workspace isolation, device pairing, message queue, delivery state machine, API keys. |
| **Public API** | A focused `/v1` API for sending and reading messages from your own code. |
| **Device protocol** | The `/device/v1` API used by the Android app; documented for custom clients. |

## Key concepts

### Workspace

Every account gets a personal workspace. Devices, messages, and API keys belong
to that workspace. All data access is scoped to the workspace, so one customer
cannot see another customer's messages. Team members and invitations are not
available yet.

### Device or gateway

A paired Android phone. The device has a name, a phone number, SIM information,
an app version, permissions, and a last-seen timestamp. Device tokens are
revocable; removing a device stops it from claiming messages immediately.

### Message queue

Outbound messages start as `queued`. When a phone asks for work, it claims a
message and the status becomes `fetched`. The phone sends the SMS and reports
`sent`, `delivered`, or `failed`.

TxtFlow uses **at-most-once dispatch**: a claimed message is never silently sent
twice. If the phone does not report a result before its lease expires, the message
becomes a visible `failed/lease_expired`. You can retry it explicitly; retry
creates a new message.

### Inbound SMS

Incoming messages received while the gateway app is connected are forwarded to
the platform and shown in the dashboard. TxtFlow does not read the phone's entire
SMS history and does not import old conversations.

## What works today

- Account creation, email verification, password reset, and session login.
- One-time QR or short-code pairing with a per-device token.
- Server-managed polling interval and preferred SIM.
- Device heartbeat, battery, network, SIM, permission, and app-version reporting.
- Outbound SMS from the web dashboard or the public API.
- Delivery states: queued, fetched, sent, delivered, failed.
- Inbound SMS forwarding and local notifications.
- API keys with send and read scopes.
- Signed Android release with checksums and a download page.
- Responsive web dashboard for desktop and phone browsers.

## What is not available yet

These are planned, but you should not expect them today:

- Contacts, groups, segments, templates, and CSV imports.
- Scheduled messages and recurring sends.
- Rule-based auto-replies and keyword automations.
- Server-side webhooks with delivery logs and signatures.
- Team members, roles, and shared workspaces.
- Firebase Cloud Messaging push wake-ups.
- A published self-hosting guide.
- iOS gateway support (the gateway is Android-only).

See [Roadmap](/docs/roadmap) for the current status.

## How much it costs

The hosted platform is **free during beta**. Your carrier still charges for SMS
in your normal mobile plan, and personal SIMs may have limits on application
traffic. Review [Terms of Use](/terms) and your carrier's rules before sending
messages at volume.

## Quick links

- [Getting Started](/docs/getting-started) — the five-minute path.
- [Android App](/docs/android-app) — installation, permissions, and updates.
- [Messages](/docs/messages) — delivery semantics and retries.
- [Public API](/docs/api) — send from your own code.
- [Troubleshooting](/docs/troubleshooting) — when something is not working.
- [FAQ](/docs/faq) — direct answers.
