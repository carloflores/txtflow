# Deployment

## Development

```bash
docker compose -f deploy/docker-compose.dev.yml up -d db
```

This starts Postgres 16 on `127.0.0.1:55432` with user/password/database `txtflow`.

## Production (planned)

- API and worker containers
- Managed Postgres
- Redis
- S3-compatible object storage
- Caddy or nginx for TLS
- Sentry and uptime monitoring
- Nightly database/uploads backups with restore drills

## Self-hosting (planned)

A Docker Compose bundle with Postgres, Redis, API, worker, Caddy, and optional
object storage, plus a full deployment guide. The app is the same binary; the QR
code points at the self-hosted URL.
