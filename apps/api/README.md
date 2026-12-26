# TxtFlow API

FastAPI control plane for the TxtFlow platform. Production self-hosting lives in
`deploy/selfhost/`.

## Local development

```bash
cd apps/api
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp ../../.env.example .env
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000
```

The API defaults to Postgres on `127.0.0.1:55432`; start it with
`make db-up` from the repository root.

## Layout

```text
app/
  core/          config, database, security, email, rate limits
  modules/
    auth/        users, sessions, email verification, password reset
    workspaces/  workspaces and memberships
    devices/     pairing, device tokens, heartbeat, config
    messages/    outbound queue, claims, statuses, inbound, public API
    api_keys/    workspace keys and scopes
    plugins/     manifests, sandbox assets, record store, SDK actions
  main.py        application factory and health endpoints
migrations/      Alembic revisions
tests/           API tests
```

## Implemented endpoints

```text
POST   /api/auth/signup, /login, /logout, /verify-email,
       /resend-verification, /forgot-password, /reset-password
GET    /api/auth/me
GET    /api/instance
GET    /api/workspace, /api/workspaces
PATCH  /api/workspace
POST   /api/workspaces
POST   /api/devices/pairing-codes
GET    /api/devices, /api/devices/{id}, /api/devices/pairing-codes/{id}
PATCH  /api/devices/{id}
DELETE /api/devices/{id}
POST   /device/v1/pair
GET    /device/v1/config
POST   /device/v1/heartbeat
GET    /device/v1/messages
POST   /device/v1/messages/{id}/status
POST   /device/v1/inbound
POST   /api/messages
GET    /api/messages, /api/messages/{id}
GET    /api/messages/threads, /api/messages/threads/{phoneNumber}
GET    /api/messages/contact-directory
POST   /api/messages/{id}/retry
POST   /api/api-keys
GET    /api/api-keys
DELETE /api/api-keys/{id}
GET    /api/plugins, /api/plugins/store, /api/plugins/navigation
POST   /api/plugins, /api/plugins/import, /api/plugins/install,
       /api/plugins/{id}/update
GET    /api/plugins/{id}, /api/plugins/{id}/bundle
PUT    /api/plugins/{id}/bundle
PATCH  /api/plugins/{id}
DELETE /api/plugins/{id}
GET    /api/plugins/{id}/records/{collection}
POST   /api/plugins/{id}/records/{collection}
POST   /api/plugins/{id}/records/{collection}/bulk
POST   /api/plugins/{id}/records/{collection}/bulk-delete
GET    /api/plugins/{id}/records/{collection}/{recordId}
PATCH  /api/plugins/{id}/records/{collection}/{recordId}
DELETE /api/plugins/{id}/records/{collection}/{recordId}
POST   /api/plugins/{id}/actions/send-message
GET    /api/plugins/{id}/actions/devices
GET    /api/plugins/{id}/assets/{path}
GET    /api/plugins/runtime/sdk.js
POST   /v1/messages
GET    /v1/messages/{id}
```

## Conventions

- Tenant-scoped tables carry `workspace_id`.
- Passwords use Argon2id. Session, email, device, and API key tokens are stored as
  SHA-256 hashes.
- Web sessions use an HTTP-only cookie plus a double-submit CSRF cookie.
- Device and API-key requests use `Authorization: Bearer ...`.
- `SIGNUP_MODE` controls public signup: `open`, `first_user` (default), or `closed`.
  The first account bootstraps an instance; public signup closes afterward.
- `ALLOW_CONSOLE_EMAIL=true` permits the console email backend in production.
  Links are printed to logs, so use it only with access-controlled logs.
- Domain errors are raised as `AppError` subclasses and rendered as JSON.
- Outbound delivery is at-most-once: a claim has a lease; an expired lease becomes
  `failed/lease_expired` and is never silently re-sent.

## Security controls

- Passwords use Argon2id; unknown-email logins still verify a dummy hash to avoid
  account-enumeration timing leaks.
- Sessions have an absolute TTL and an idle timeout. Session, email, device, API
  key, and pairing-code secrets are stored only as hashes; pairing codes use an
  HMAC keyed with `APP_SECRET` because they are short and human-typed.
- Web mutations require both the CSRF cookie and the `X-CSRF-Token` header.
  CORS origins must be explicit and HTTPS in production.
- Validation errors return field names and safe messages, never the submitted
  password or other input values.
- Request bodies over `MAX_REQUEST_BODY_BYTES` are rejected. Plugin endpoints use
  `MAX_PLUGIN_REQUEST_BYTES` (2 MB by default) with separate bundle and file caps.
  Reverse proxies should enforce the same limits.
- API responses are `no-store` and carry CSP, frame-denial for normal endpoints,
  nosniff, no-referrer, and related headers. Plugin assets are the exception: they
  are served with a sandbox CSP and `X-Frame-Options: SAMEORIGIN` so the dashboard
  can embed them. See [`docs/plugins.md`](../../docs/plugins.md).
- Login, signup, password reset, web sends, workspace creation, API key creation,
  and pairing-code creation are rate limited. Use Redis before scaling to multiple
  workers.
- Production refuses insecure cookies, HTTP public URLs, wildcard CORS/hosts,
  the console email backend, and weak application secrets.
