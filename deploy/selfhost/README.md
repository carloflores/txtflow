# Self-hosted TxtFlow

Production bundle for a single-server TxtFlow instance: Postgres, FastAPI, the
Vue dashboard, and Caddy for automatic HTTPS.

## Requirements

- Linux server with Docker Engine 24+ and Compose v2.
- Domain `A`/`AAAA` record pointing at the server.
- Ports `80` and `443` open.
- About 2 GB RAM and 10 GB disk.

## Setup

```bash
cp .env.example .env
openssl rand -hex 32   # APP_SECRET
openssl rand -hex 24   # POSTGRES_PASSWORD
$EDITOR .env
docker compose up -d --build
docker compose ps
docker compose logs -f api
```

Set `TXTFLOW_DOMAIN`, `ACME_EMAIL`, `APP_SECRET`, and `POSTGRES_PASSWORD` before
starting. Wait for `Application startup complete`, then open
`https://<TXTFLOW_DOMAIN>` and create the first account.

Public signup closes after the first account when `SIGNUP_MODE=first_user` (the
default). Set it to `open` temporarily to add another account.

## Email

The default `EMAIL_BACKEND=console` prints verification and password-reset links
to the API log:

```bash
docker compose logs api | grep verify
```

For real delivery, set `EMAIL_BACKEND=resend`, `RESEND_API_KEY`, `EMAIL_FROM`, and
`ALLOW_CONSOLE_EMAIL=false`.

## Health

```bash
curl https://<TXTFLOW_DOMAIN>/health-check
curl https://<TXTFLOW_DOMAIN>/api/health
```

## Backups

```bash
mkdir -p backups
docker compose exec -T db pg_dump -U txtflow -d txtflow -Fc > backups/txtflow.dump
```

See `apps/site/src/content/docs/docs/operations.md` in the repository, or
`https://txtflow.carlodflores.me/docs/operations/`, for restore, upgrade, and
secret-rotation steps.

## Upgrade

```bash
cd txtflow
git pull
cd deploy/selfhost
docker compose up -d --build
```

Migrations run automatically when the API starts. Take a database dump first.

## Custom reverse proxy

If you already run a reverse proxy, remove the `caddy` service and publish `web`
on `127.0.0.1:8080`. Terminate TLS at your proxy, set the public HTTPS URLs,
`SECURE_COOKIES=true`, `TRUSTED_HOSTS`, `TRUST_PROXY_HEADERS=true`, and the real
`TRUSTED_PROXY_HOPS`.

Never publish Postgres or the API container.
