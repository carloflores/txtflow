# Roadmap

Milestones are outcome-based. Dates are intentionally omitted.

## M0 — Foundations

- New public monorepo, licenses, security policy, CI.
- Postgres schema and migration workflow.
- Product decisions: thin app, sideload distribution, open source, package.

**Status:** complete (repo, licensing, docs, CI, Postgres/Alembic).

## M1 — Platform walking skeleton

The first complete loop: sign up → pair a phone → send and receive SMS → see
status in the web. One developer can send via API.

- Workspaces, users, sessions, email verification. **Done**
- Device pairing codes and per-device tokens. **Done**
- Server-driven device configuration. **Done**
- Message claim/lease/status/inbound pipeline with at-most-once dispatch. **Done**
- API keys and `POST /v1/messages`. **Done**
- Minimal web onboarding, devices, messages, API keys. **Done**
- Thin Android gateway: pairing, permissions, SIM, status, logs. **Done**
- Signed release APK, download page, update manifest, install guide. **Next**
- Full docs quickstarts (short versions are in the web app).

**Status:** the platform loop is complete and tested on an Android emulator. Next is
the signed APK release, install/update flow, and public documentation.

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
