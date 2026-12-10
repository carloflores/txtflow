# TxtFlow API

FastAPI control plane for the TxtFlow platform.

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
  main.py        application factory and health endpoints
migrations/      Alembic revisions
tests/           API tests
```

## Implemented endpoints

```text
POST   /api/auth/signup, /login, /logout, /verify-email,
       /resend-verification, /forgot-password, /reset-password
GET    /api/auth/me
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
POST   /api/messages/{id}/retry
POST   /api/api-keys
GET    /api/api-keys
DELETE /api/api-keys/{id}
POST   /v1/messages
GET    /v1/messages/{id}
```

## Conventions

- Tenant-scoped tables carry `workspace_id`.
- Passwords use Argon2id. Session, email, device, and API key tokens are stored as
  SHA-256 hashes.
- Web sessions use an HTTP-only cookie plus a double-submit CSRF cookie.
- Device and API-key requests use `Authorization: Bearer ...`.
- Domain errors are raised as `AppError` subclasses and rendered as JSON.
- Outbound delivery is at-most-once: a claim has a lease; an expired lease becomes
  `failed/lease_expired` and is never silently re-sent.
