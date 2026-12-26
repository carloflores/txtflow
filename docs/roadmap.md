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
- Signed release APK, GitLab release, install guide. **Done**
- Self-hosting bundle with Postgres, Nginx, and Caddy. **Done**
- Public Astro + Starlight docs and download site. **Done**

**Status:** the platform loop and self-hosting path are complete. Next is hardening
and the daily-use control plane.

## M2 — Daily-use control plane

- Contacts, groups, templates, schedules.
- Message search, filters, retry, status timeline.
- Remote device commands (pause/resume, sync, test).
- Server-side webhooks with retries, signing, and delivery logs.
- Responsive dashboard and onboarding polish.

## M2.5 — Plugin platform

- Sandboxed plugin runtime, SDK, and manifest-validated record store. **Done**
- In-dashboard plugin store, bundle import/export, and plugin studio. **Done**
- Contacts & Groups as the first official plugin. **Done**
- Operator-hosted registry and plugin signing. **Planned**

## M3 — Developer platform

- Full public API v1, API keys and scopes.
- Webhook management UI and replay.
- OpenAPI reference, examples, sandbox.
- Rate limits and usage page.

## M4 — Automation and teams

- Keyword/field/rule automations.
- Team invites, roles, audit log.
- Usage limits and fair-use controls.

## M5 — Hardening

- Delivery reliability, outbox, FCM wake-ups.
- Security review, backup/restore drills, monitoring.
- Play Protect/install documentation and community support.
- Upgrade and migration guidance for operators.

## Out of scope for now

- Google Play Store distribution. The app is a signed APK distributed directly.
- Billing.
- iOS gateway.
- MMS support.
- Marketing bulk-SMS features.
