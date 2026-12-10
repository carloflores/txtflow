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

## Limitations to plan for

TxtFlow is a thin gateway over a real phone and SIM. It does not replace a
carrier, and it cannot exceed what the carrier, Android, or the local network
allows. These limits are structural, not settings you can turn off.

> **Short version:** TxtFlow is built for low-volume transactional SMS from your
> own number on an Android phone. It is not a good fit for guaranteed delivery,
> high-volume or marketing blasts, virtual numbers or shortcodes, MMS, or iOS
> gateways.

### Carrier and routing limits

- **Messages come from the SIM's number.** There is no TxtFlow virtual number,
  shortcode, or alphanumeric sender ID. The recipient sees whatever number the
  carrier presents for that SIM.
- **The SIM needs an SMS-capable plan.** Prepaid credit, roaming, and
  international rules still apply. A data or Wi-Fi connection is not enough to
  send an SMS; the phone must have carrier service. International destinations
  may be blocked or billed at premium rates.
- **Throughput is not guaranteed.** Carriers apply their own rate limits, and
  personal SIMs are not intended for high-volume application traffic. Sending
  too quickly can trigger throttling, filtering, failures, or SIM suspension.
  There is no universal messages-per-second number; test with your carrier.
- **Carriers can filter or block messages after they leave the phone.** Spam
  filters, URL rules, content policies, and local A2P regulations are outside
  TxtFlow's control. Marketing, identical high-frequency messages, and
  shortened links are more likely to be filtered. Consent and opt-out rules
  still apply.
- **Delivery reports are optional.** `delivered` appears only when the carrier
  returns a report. `sent` means Android handed the SMS to the radio, not that
  the recipient received it. Some carriers never report, so messages can stay
  `sent` indefinitely. TxtFlow cannot confirm handset delivery without a report.
- **SMS only, not MMS, RCS, or group messaging.** Multipart SMS is supported
  and billed per segment. Pictures, group threads, RCS, and app-to-app messaging
  are out of scope.
- **Outages are outside our control.** Carrier congestion, routing problems,
  and local network outages delay or fail sends. TxtFlow queues work, but it
  cannot route around a carrier.

### App and device limits

- **Android only.** The gateway needs Android SMS APIs, so there is no iOS
  gateway. The dashboard and public API work in any modern browser.
- **A phone must be online and running the gateway.** If the phone is off,
  offline, in airplane mode, or the service is paused, outbound messages wait in
  the queue and inbound sync waits. Nothing is lost while queued, but nothing is
  sent either.
- **Background pickups are not instant.** With the app open and the service
  running, it checks about every 60 seconds. With the app closed, Android
  WorkManager runs at a minimum interval of about 15 minutes. For urgent OTPs,
  keep the app open or use a device that is allowed to keep the service alive.
- **The operating system can still stop background work.** Battery savers and
  OEM task managers (Xiaomi, Oppo, Realme, Vivo, and others) may kill the
  gateway. Allow TxtFlow to ignore battery optimization and enable
  autostart/background activity; otherwise messages can fail or arrive late.
- **Permissions and SIM are hard dependencies.** Sending needs SMS permission
  and a ready SIM. Phone/SIM access lets the app identify the sender line, and
  notification permission keeps the gateway status visible on Android 13+.
  Revoking SMS permission, removing the SIM, or losing service stops sends.
  Dual-SIM phones use the preferred SIM configured in **Devices**.
- **At-most-once dispatch can surface a false failure.** A claimed message is
  never silently sent twice. If the phone does not report back within the
  30-minute lease, TxtFlow marks it `failed` with `lease_expired`; a manual
  retry creates a new message. Check the phone before retrying an ambiguous
  send.
- **The app does not import your SMS history.** It forwards messages received
  while it is installed, paired, and permissioned. Old threads, contacts, and
  messages received before setup are not uploaded. If the app is temporarily
  offline, received messages are kept in a local outbox and retried.
- **The app is not a messaging app.** There is no contact list, conversation
  view, or general composer. The dashboard is the control plane; the app is the
  gateway.

### Beta and scale limits

- **Low volume by design.** The queue and SIM model are built for transactional
  volume, not broadcast. Features that assume lists or schedules are not
  available yet; see the next section and the [Roadmap](/docs/roadmap).
- **The hosted beta has no SLA.** It is free, may change, and applies API rate
  limits and fair-use limits. Do not make it the only path for a critical
  workflow without a fallback. See [Public API](/docs/api) and
  [Terms of Use](/terms).
- **Self-hosting is not documented yet.** A supported deployment guide is still
  planned; the hosted service is the supported path today.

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
- [Build with TxtFlow](/docs/build-with-txtflow) — integrate the API step by step.
- [AI-Assisted Integration](/docs/ai-assisted-integration) — a prompt for Claude
  and other coding assistants.
- [Android App](/docs/android-app) — installation, permissions, and updates.
- [Messages](/docs/messages) — delivery semantics and retries.
- [Public API](/docs/api) — send from your own code.
- [Troubleshooting](/docs/troubleshooting) — when something is not working.
- [FAQ](/docs/faq) — direct answers.
