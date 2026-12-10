# Roadmap

Milestones are outcome-based. Dates are intentionally omitted.

## M0 — Foundations

- New public monorepo, licenses, security policy, CI.
- Postgres schema and migration workflow.
- Product decisions: thin app, sideload distribution, open source, package.

**Status:** in progress.

## M1 — Platform walking skeleton

The first complete loop: sign up → pair a phone → send and receive SMS → see
status in the web. One developer can send via API.

- Workspaces, users, sessions, email verification.
- Device pairing codes and per-device tokens.
- Server-driven device configuration.
- Message claim/lease/status/inbound pipeline with at-most-once dispatch.
- Thin Android gateway: pairing, permissions, SIM, status, logs.
- Minimal web onboardng, devices, messages, settings.
- Minimal API key and `POST /v1/messages`.
- Signed release APK, download page, update manifest, install guide.
- Docs quickstarts.

**Status:** API foundation started; device pairing and messaging next.

## M2 — Daily-use control plane

- Contacts, groups, templates, schedules.
- Message search, filters, retry, status timeline.
- Remote device commands (pause/resume, sync, test).
- Server-side webhooks with retries, signing, and delivery logs.
- Responsive dashboard and onboarding polish.

## M3 — Developer platform

- Full public API v1, API keys and scopes.
- Webhook management UI and replay.
- OpenAPI reference, examples, sandbox.
- Rate limits and usage page.

## M4 — Automation and teams

- Keyword/field/rule automations.
- Team invites, roles, audit log.
- Usage limits and fair-use controls.

## M5 — Public beta and hardening

- Delivery reliability, outbox, FCM wake-ups.
- Security review, backups, monitoring, abuse controls.
- Play Protect/install documentation and community support.
- Open beta with a small cohort.

## Out of scope for now

- Google Play Store distribution. The app is a signed APK distributed directly.
- Billing.
- iOS gateway.
- MMS support.
- Marketing bulk-SMS features.
