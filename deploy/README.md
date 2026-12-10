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

## Production security requirements

- Terminate TLS for the API and web app; set `WEB_BASE_URL` and
  `PUBLIC_BASE_URL` to `https://` URLs and `SECURE_COOKIES=true`.
- Set a random `APP_SECRET` of at least 32 characters. Do not reuse the example
  value, and store it in a secret manager.
- Set explicit `TRUSTED_HOSTS` and `CORS_ORIGINS`. The API rejects wildcard CORS
  origins.
- Put the API behind a reverse proxy that overwrites `X-Forwarded-For`. Enable
  `TRUST_PROXY_HEADERS` and set `TRUSTED_PROXY_HOPS` to the real proxy count.
- Enforce a request body limit (64 KiB is a reasonable default) and request
  timeouts at the proxy. The API also checks `Content-Length`.
- Use `EMAIL_BACKEND=resend` with `RESEND_API_KEY`, not the console backend.
- Use a shared rate limiter (Redis) before running multiple API workers; the
  built-in limiter is in-memory.
- Serve the web build with `apps/web/public/_headers` or equivalent security
  headers from the CDN.
- Restrict database network access, use a least-privilege database role, and
  encrypt backups.
- Keep the Android release keystore and `key.properties` backed up outside the
  repository. Release builds fail if the signing key is missing.
