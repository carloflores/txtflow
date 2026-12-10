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

## Conventions

- Tenant-scoped tables carry `workspace_id`.
- Passwords use Argon2id. Session and email tokens are stored as SHA-256 hashes.
- Web sessions use an HTTP-only cookie plus a double-submit CSRF cookie.
- Domain errors are raised as `AppError` subclasses and rendered as JSON.
