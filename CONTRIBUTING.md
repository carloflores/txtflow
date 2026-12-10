# Contributing to TxtFlow

Thanks for helping. TxtFlow is a platform: the API, web dashboard, Android
gateway, and documentation all matter.

## Before you start

- Read `README.md` and `docs/`.
- For security issues, follow `SECURITY.md` instead of opening a public issue.
- For large changes, open an issue describing the problem and the proposed shape.

## Development setup

```bash
docker compose -f deploy/docker-compose.dev.yml up -d db
cp .env.example .env
cd apps/api
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
alembic upgrade head
.venv/bin/pytest
.venv/bin/uvicorn app.main:app --reload --port 8000
```

## Pull requests

- Keep changes focused and explain the user-visible behavior.
- Add or update tests.
- Run `ruff check app tests` and `pytest`.
- Do not commit secrets, `.env`, keystores, APKs, database files, or uploaded data.
- Update docs when behavior or setup changes.

## Commit style

Use a short imperative subject, for example:

```text
feat(api): add device pairing codes
fix(web): handle expired sessions
docs: document APK installation
```

## Code of conduct

Be respectful and constructive. See `CODE_OF_CONDUCT.md`.
