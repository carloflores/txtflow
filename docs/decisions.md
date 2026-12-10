# Decisions

Short, dated records of choices that shape the platform. Add a new entry rather
than rewriting history.

## 2026-12-11 — The Android app becomes a thin gateway

The app will not contain the messaging, contacts, groups, schedules, or automation
UI. It pairs, syncs configuration, sends and receives SMS, reports status, and
shows diagnostics. The web is the source of truth.

**Why:** removes split-brain local messages, cuts maintenance, makes onboarding
possible for non-technical users, and keeps one binary for every account.

## 2026-12-11 — Direct APK distribution, not Google Play

Google Play restricts SMS permissions to default handlers or approved exception
use cases. TxtFlow will ship a signed APK from its own download page.

**Consequences:** installation, trust, Play Protect warnings, and updates become
product features. The app will request only the permissions it needs, publish
checksums and a signing-certificate fingerprint, and support open-source builds.

## 2026-12-11 — Open source

- Server: AGPL-3.0-or-later.
- Gateway and contracts: Apache-2.0.
- Docs: CC BY 4.0.

**Why:** trust for a sideloaded SMS app, self-hosting, developer adoption, and a
credible free platform.

## 2026-12-11 — New package identity

The platform app is `app.txtflow.gateway`, with a fresh release signing key. The
old `com.carlodflores.txtflow` debug builds are legacy and will not be distributed.

## 2026-12-11 — Postgres, fresh schema

The prototype MariaDB data is not migrated. The platform starts on Postgres with
Alembic. Workspaces exist from day one; team invites come later.

## 2026-12-11 — Hosted free tier first

Run a free hosted instance. Self-hosting is supported by the architecture and
documented later. Fair-use limits protect the service and the phones.

## 2026-12-11 — Delivery guarantee

At-most-once dispatch, at-least-once reporting. A claimed message is never
silently re-sent. Lease expiry becomes a visible failure; manual retry creates a
new message row. Inbound messages and status reports are idempotent.
