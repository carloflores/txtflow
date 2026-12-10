# TxtFlow

**Turn an Android phone into an SMS gateway. Manage it from the web.**

TxtFlow is a free, open-source SMS platform. A small Android app turns a phone and
its own SIM into a gateway. The web dashboard is the control plane: pair devices,
send messages, manage contacts, configure automations, and inspect delivery.

The Android app is deliberately thin. It has no per-user API URL, token, header,
or webhook configuration. Pairing is a QR scan (or a short code), and all
configuration is server-driven. One build serves every user and every self-hosted
instance.

> **Status:** the platform loop is working end-to-end. The API provides accounts,
> workspaces, pairing, delivery claims/statuses, inbound dedupe, and API keys. The
> web dashboard covers onboarding, devices, messages, and API keys. The thin Android
> gateway pairs by QR/code, syncs config, sends/receives SMS, and reports native
> delivery statuses. The signed APK release, update manifest, and full docs site are
> the next milestone. The legacy prototype is archived outside this repository.

## Why

Most Android SMS gateways are DIY tools: paste an API URL, a token, custom headers,
a webhook URL, and then keep a second copy of every message on the phone. That is
hard to set up, hard to support, and easy to get wrong.

TxtFlow separates the two jobs:

- **Web = control plane.** Onboarding, devices, messages, contacts, templates,
  schedules, automations, API keys, webhooks, logs, and docs.
- **Android = gateway runtime.** Pairs once, syncs configuration, sends and
  receives SMS, reports status, and uploads diagnostics.

## Repository layout

```text
apps/
  api/          FastAPI control plane
  web/          Vue dashboard (migrated from the legacy app)
  gateway/      Flutter Android gateway (package app.txtflow.gateway)
packages/
  contracts/    OpenAPI, device protocol, shared schemas
docs/           Documentation site
deploy/         Docker Compose, reverse proxy, deployment assets
scripts/        Release and maintenance scripts
```

## Quickstart (API)

Requirements: Python 3.12+, Docker, [uv](https://docs.astral.sh/uv/) (optional).

```bash
# 1. Start Postgres
docker compose -f deploy/docker-compose.dev.yml up -d db

# 2. Configure
cp .env.example .env
# edit .env if needed

# 3. Install and migrate
cd apps/api
uv venv --python 3.12
uv pip install -e ".[dev]"
cp ../../.env .env
alembic upgrade head

# 4. Run
uv run uvicorn app.main:app --reload --port 8000
```

API docs: <http://localhost:8000/api/docs> (enable with `ENABLE_API_DOCS=true`).

Health: <http://localhost:8000/api/health>

## Development commands

```bash
make api-install      # create venv and install dependencies
make api-migrate      # run Alembic migrations
make api-test         # run API tests
make api-lint         # ruff
make api-run          # uvicorn
```

## Documentation

- Product and architecture: [`docs/`](docs/)
- Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Security: [`SECURITY.md`](SECURITY.md)
- Licensing: [`LICENSING.md`](LICENSING.md)

## License

- Platform server: AGPL-3.0-or-later (see [`LICENSE`](LICENSE))
- Android gateway and contracts: Apache-2.0 (see [`apps/gateway/LICENSE`](apps/gateway/LICENSE))
- Documentation: CC BY 4.0 (see [`docs/LICENSE`](docs/LICENSE))

TxtFlow is free to use and self-host. The hosted service is a convenience, not a
lock-in.
