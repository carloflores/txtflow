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
use cases. TxtFlow ships a signed APK from GitLab Releases and documents building it from source.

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

## 2026-12-12 — Self-hosted only

TxtFlow is distributed as self-hosted software. There is no hosted tier, hosted
signup, or central service. Operators run the Docker Compose bundle on their own
hardware and control their own data.

**Why:** the product is an SMS gateway over a personal SIM. Self-hosting keeps the
message path, credentials, and data under the operator's control and avoids
carrier/abuse risk that a shared hosted instance would carry.

**Consequences:** the public site is marketing and documentation only. The landing
page leads to a self-hosting guide, not an account signup. Deployment, backups,
TLS, and upgrades are first-class documentation.

## 2026-12-12 — First-user bootstrap, then closed signup

A new instance allows the first account, then public signup closes by default
(`SIGNUP_MODE=first_user`). Operators can temporarily set `SIGNUP_MODE=open` or
lock it with `closed`.

**Why:** self-hosted instances are often single-tenant. Open registration on a
public host is an abuse surface, especially with SMS attached.

## 2026-12-12 — Astro + Starlight public site

The landing page, docs, and download page live in `apps/site`, built with Astro
and Starlight and deployed to Vercel. The dashboard no longer renders marketing or
docs routes.

**Why:** static HTML for docs and SEO, Pagefind search and code copy for free, a
clean deploy boundary, and no marketing code shipped inside the authenticated app.

## 2026-12-11 — Delivery guarantee

At-most-once dispatch, at-least-once reporting. A claimed message is never
silently re-sent. Lease expiry becomes a visible failure; manual retry creates a
new message row. Inbound messages and status reports are idempotent.

## 2026-12-14 — Plugins are sandboxed manifests, not core features

Contacts and groups ship as the first official plugin instead of being hardcoded
into the dashboard. A plugin is a validated JSON manifest plus text files. Its UI
runs in an iframe with `sandbox="allow-scripts allow-forms"` and an opaque origin;
it reaches the platform only through an allow-listed postMessage SDK.

**Why:** users can build and share extensions without rebuilding the dashboard,
and the core stays small. The sandbox keeps third-party code away from session
cookies and the parent DOM, and blocks direct fetch/XHR/WebSocket access.
Manifest-declared collections give plugins real storage without dynamic SQL
migrations. Messaging capabilities are explicit and re-checked on the server.

**Consequences:** plugin install/update is an admin action equivalent to trusting
the plugin with its declared permissions. Bundles are text-only and limited to
1 MB. There is no hosted registry yet; sharing uses exported JSON bundles.
Uninstalling deletes the plugin's records for every workspace.
