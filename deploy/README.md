# Deployment

## Development

```bash
docker compose -f deploy/docker-compose.dev.yml up -d db
```

This starts Postgres 16 on `127.0.0.1:55432` with user/password/database `txtflow`.

## Self-hosting

The supported production path is `deploy/selfhost/`:

```bash
cd deploy/selfhost
cp .env.example .env
# set TXTFLOW_DOMAIN, ACME_EMAIL, APP_SECRET, POSTGRES_PASSWORD
docker compose up -d --build
```

It runs Postgres, the API, Nginx serving the dashboard, and Caddy for automatic
HTTPS. See `deploy/selfhost/README.md` and the public
[self-hosting quickstart](https://txtflow.carlodflores.me/docs/self-hosting/).

## Public site

The landing page, docs, and download page are a separate Astro app in
`apps/site/`. They deploy to Vercel with the project root set to `apps/site`.
See `apps/site/README.md`.

## Production security requirements

- Terminate TLS for the API and web app; set `WEB_BASE_URL` and `PUBLIC_BASE_URL`
  to `https://` URLs and `SECURE_COOKIES=true`.
- Set a random `APP_SECRET` of at least 32 characters. Do not reuse the example
  value, and store it in a secret manager.
- Set explicit `TRUSTED_HOSTS` and `CORS_ORIGINS`. The API rejects wildcard CORS
  origins.
- Put the API behind a reverse proxy that overwrites `X-Forwarded-For`. Enable
  `TRUST_PROXY_HEADERS` and set `TRUSTED_PROXY_HOPS` to the real proxy count.
- Enforce a request body limit (64 KiB is a reasonable default) and request
  timeouts at the proxy. The API also checks `Content-Length`.
- Use `EMAIL_BACKEND=resend` with `RESEND_API_KEY` when possible. The console
  backend requires `ALLOW_CONSOLE_EMAIL=true` and prints links to logs.
- Use a shared rate limiter (Redis) before running multiple API workers; the
  built-in limiter is in-memory.
- Restrict database network access, use a least-privilege database role, and
  encrypt backups.
- Keep the Android release keystore and `key.properties` backed up outside the
  repository. Release builds fail if the signing key is missing.
