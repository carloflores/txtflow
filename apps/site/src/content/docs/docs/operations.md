---
title: Operations
description: Backups, restores, upgrades, logs, TLS, secret rotation, and recovery for a self-hosted TxtFlow instance.
---

Run these commands from `deploy/selfhost/`. The compose project owns four
services: `caddy`, `web`, `api`, and `db`.

## Health checks

```bash
docker compose ps
curl https://sms.example.com/health-check
curl https://sms.example.com/api/health
```

`/health-check` returns `OK` without touching the database. `/api/health` returns
`{"status":"ok"}` only when Postgres responds.

## Logs

```bash
docker compose logs -f api
docker compose logs -f web
docker compose logs -f caddy
docker compose logs -f db
```

The API logs verification and password-reset links when `EMAIL_BACKEND=console`.
Treat those logs as secrets.

## Backups

Back up Postgres on a schedule and keep copies off the server. A logical dump is
portable across minor versions and easy to verify.

```bash
mkdir -p backups
docker compose exec -T db pg_dump -U txtflow -d txtflow -Fc \
  > "backups/txtflow-$(date +%F-%H%M).dump"
```

Recommended cron job:

```text
15 2 * * * cd /srv/txtflow/deploy/selfhost && docker compose exec -T db pg_dump -U txtflow -d txtflow -Fc > backups/txtflow-$(date +\%F).dump
```

Rotate old dumps, encrypt them at rest, and copy them to another machine or object
storage. A backup that has never been restored is only a hope.

## Restore a backup

Stop the application containers so nothing writes during the restore:

```bash
docker compose stop api web
```

Recreate the database and load the dump:

```bash
docker compose exec -T db psql -U txtflow -d postgres -c \
  'DROP DATABASE IF EXISTS txtflow WITH (FORCE);'
docker compose exec -T db createdb -U txtflow txtflow
docker compose exec -T db pg_restore -U txtflow -d txtflow --clean --if-exists \
  < backups/txtflow-YYYY-MM-DD.dump
docker compose up -d
```

Then verify:

```bash
curl https://sms.example.com/api/health
docker compose logs api
```

## Upgrade

```bash
cd /srv/txtflow
git fetch --tags
git checkout <tag-or-main>
cd deploy/selfhost
docker compose exec -T db pg_dump -U txtflow -d txtflow -Fc > backups/pre-upgrade.dump
docker compose up -d --build
docker compose logs -f api
```

The API container runs `alembic upgrade head` before it starts. If the new version
fails to boot, roll back the source and rebuild. A backup is the only reliable
rollback when a migration is not reversible.

Pin a tag for production. Following `main` is fine for evaluation but not for an
instance you depend on.

## TLS and reverse proxies

Caddy obtains and renews certificates automatically when:

- DNS points at the server.
- Ports `80` and `443` are reachable.
- `TXTFLOW_DOMAIN` matches the hostname exactly.

Certificate state lives in the `caddy_data` volume. Back it up if you want to avoid
re-issuance after a rebuild.

If you already run a reverse proxy, remove the `caddy` service, expose `web` on
`127.0.0.1:8080`, and terminate TLS at your proxy. Then:

- Set `PUBLIC_BASE_URL` and `WEB_BASE_URL` to the public `https://` URL.
- Set `SECURE_COOKIES=true`.
- Set `TRUSTED_HOSTS` to the real hostname.
- Set `TRUST_PROXY_HEADERS=true` and `TRUSTED_PROXY_HOPS` to the number of proxies
  that append to `X-Forwarded-For`.
- Keep the request body limit at 64 KiB.
- Do not expose Postgres or the API container directly.

## Secrets

| Secret | Where | Rotation impact |
| --- | --- | --- |
| `APP_SECRET` | `.env` | Invalidates outstanding pairing codes and CSRF tokens. Existing sessions remain valid but browser writes may fail until the page reloads. |
| `POSTGRES_PASSWORD` | `.env` | Update the database role and the API URL together, then restart both. |
| `RESEND_API_KEY` | `.env` | Rotate in Resend, update `.env`, restart `api`. |
| Device tokens | Database | Remove and re-pair the device. |
| API keys | Database | Revoke and create a new key in the dashboard. |

If `APP_SECRET` is exposed, rotate it immediately and assume outstanding pairing
codes are compromised.

## Disk and database

```bash
docker system df
docker compose exec db psql -U txtflow -d txtflow -c \
  "SELECT pg_size_pretty(pg_database_size('txtflow'));"
```

The database grows with message history. There is no retention job yet. If you need
one, schedule a reviewed SQL delete rather than truncating tables. Back up first.

Old Docker images and build caches can be pruned:

```bash
docker image prune -f
docker builder prune -f
```

Do not prune named volumes. `txtflow_pgdata` and `caddy_data` are the instance.

## Scaling

The default bundle runs one API process. That is the supported shape.

Before running multiple API workers or replicas:

- Replace the in-process rate limiter with a shared store such as Redis.
- Make sure only one process runs migrations, or run them as a separate release job.
- Put a load balancer in front and set `TRUSTED_PROXY_HOPS` correctly.
- Keep Postgres on a reliable host with enough connections for the worker count.

Message delivery itself is lease-based and safe across API replicas, but the rate
limiter and startup migrations are not.

## Moving to a new server

1. Take a fresh database dump.
2. Copy `deploy/selfhost/.env` and the dump to the new server.
3. Restore the dump, start the stack, and verify health.
4. Move the DNS record.
5. Re-pair phones if the public hostname changes. The device token is tied to the
   instance, but the phone stores the old server URL.

Keep `APP_SECRET` stable across the move unless you deliberately want to invalidate
pairing codes.

## Incident checklist

- **Dashboard down:** check `docker compose ps`, Caddy logs, DNS, and disk space.
- **API unhealthy:** check Postgres, migrations, and the `api` logs.
- **Phones cannot pair:** verify HTTPS reachability from the phone, the hostname in
  `TRUSTED_HOSTS`, and that the pairing code has not expired.
- **Messages stay queued:** confirm a device is online, the service is running, and
  SMS permission is granted and not blocked by Android restricted settings.
- **Messages fail after a carrier change:** check SIM state, carrier service, and
  delivery-report behavior.
- **Suspected compromise:** rotate `APP_SECRET`, revoke API keys, remove devices,
  rotate database credentials, and review logs for message contents and tokens.
