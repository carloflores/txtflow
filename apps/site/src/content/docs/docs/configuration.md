---
title: Configuration
description: Every TxtFlow environment variable, what it does, and the safe production defaults.
---

The self-hosted bundle reads `deploy/selfhost/.env`. The API also reads `.env`
from its own working directory or the repository root when you run it directly.

Copy `deploy/selfhost/.env.example` to `.env` and change every secret. The
production validator refuses to start with unsafe values.

## Core

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENVIRONMENT` | `development` | Use `production` for any internet-facing deployment. Enables the safety checks. |
| `APP_NAME` | `TxtFlow API` | Display name used in metadata and logs. |
| `APP_SECRET` | — | At least 32 random characters. Signs pairing codes and protects session material. Changing it invalidates outstanding pairing codes. |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | Public URL phones use to reach the API. Must be `https://` in production. |
| `WEB_BASE_URL` | `http://localhost:5173` | Public URL of the dashboard. Used in pairing links and email links. Must be `https://` in production. |
| `TXTFLOW_DOMAIN` | — | Compose-only: hostname Caddy uses for automatic TLS. No scheme or slash. |
| `ACME_EMAIL` | — | Compose-only: Let's Encrypt account email. |

In the bundle, `PUBLIC_BASE_URL` and `WEB_BASE_URL` are derived from
`TXTFLOW_DOMAIN`, so both point at the same origin.

## Database

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://txtflow:txtflow@127.0.0.1:55432/txtflow` | SQLAlchemy URL. Compose builds it from the Postgres service and `POSTGRES_PASSWORD`. |
| `POSTGRES_PASSWORD` | — | Compose-only: password for the `txtflow` database user. Generate a random value. |

Do not expose Postgres publicly. The compose bundle keeps it on the internal
Docker network.

## Hosts, cookies, and proxies

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENABLE_API_DOCS` | `true` | Serves `/api/docs` and `/api/openapi.json`. Set `false` in production unless you want the schema public. |
| `SECURE_COOKIES` | `false` | Must be `true` in production. Session cookies are HTTPS-only. |
| `SESSION_TTL_DAYS` | `14` | Absolute session lifetime. |
| `SESSION_IDLE_DAYS` | `7` | Session expires after this many idle days. Must be less than or equal to the TTL. |
| `MAX_REQUEST_BODY_BYTES` | `65536` | Request body cap enforced by the API. Nginx also caps requests at 64 KiB. |
| `TRUSTED_HOSTS` | `localhost,127.0.0.1` | Comma-separated Host allowlist. Compose sets it to `TXTFLOW_DOMAIN`. Wildcards are rejected. |
| `CORS_ORIGINS` | empty | Explicit browser origins. Leave empty when the dashboard and API share an origin. Wildcards are rejected. |
| `TRUST_PROXY_HEADERS` | `false` | Set `true` behind Caddy/Nginx. Compose sets it. |
| `TRUSTED_PROXY_HOPS` | `1` | Number of trusted proxies in front of the API. Use the real count. |

## Email

| Variable | Default | Purpose |
| --- | --- | --- |
| `EMAIL_BACKEND` | `console` | `console`, `memory`, or `resend`. `memory` is for tests. |
| `ALLOW_CONSOLE_EMAIL` | `false` | Must be `true` to use the console backend in production. Links are printed to the API logs. |
| `EMAIL_FROM` | `TxtFlow <hello@carlodflores.me>` | From address for verification and password-reset messages. Change it to your own domain. |
| `RESEND_API_KEY` | empty | Required when `EMAIL_BACKEND=resend`. |
| `VERIFICATION_TOKEN_TTL_HOURS` | `24` | Email verification link lifetime. |
| `PASSWORD_RESET_TOKEN_TTL_MINUTES` | `60` | Password reset link lifetime. |

The console backend is convenient for a single-admin instance:

```bash
docker compose logs api | grep verify
```

For real email delivery, create a Resend account, verify your sending domain, and
set:

```dotenv
EMAIL_BACKEND=resend
RESEND_API_KEY=re_...
EMAIL_FROM=TxtFlow <no-reply@your-domain.example>
ALLOW_CONSOLE_EMAIL=false
```

Verification is not enforced for API access, but it protects account recovery and
lets the dashboard show a verified state.

## Signup policy

| Variable | Default | Purpose |
| --- | --- | --- |
| `SIGNUP_MODE` | `first_user` | `first_user` allows the first account only. `open` allows anyone. `closed` rejects every new signup. |

For a personal instance, keep `first_user`. The first account is the owner. To add
another account temporarily:

```dotenv
SIGNUP_MODE=open
```

Restart the API after changing it. Set it back to `first_user` or `closed` when you
are done.

If the only account is lost, a database administrator can delete the user row or set
`SIGNUP_MODE=open` long enough to create a new owner. Back up the database first.

## Auth rate limits

| Variable | Default | Purpose |
| --- | --- | --- |
| `AUTH_LOGIN_LIMIT` | `10` | Login attempts per IP per window. |
| `AUTH_LOGIN_WINDOW_SECONDS` | `600` | Login window. |
| `AUTH_LOGIN_ACCOUNT_LIMIT` | `100` | Login attempts per account across all IPs per window. |
| `AUTH_LOGIN_ACCOUNT_WINDOW_SECONDS` | `3600` | Account-wide login window. |
| `AUTH_SIGNUP_LIMIT` | `5` | Signups per IP per window. |
| `AUTH_SIGNUP_WINDOW_SECONDS` | `3600` | Signup window. |

The limiter is in-process. Multiple API workers each have their own counters. Use a
reverse proxy rate limit or a shared limiter before scaling out.

## Device pairing

| Variable | Default | Purpose |
| --- | --- | --- |
| `PAIRING_CODE_TTL_MINUTES` | `10` | Pairing code lifetime. |
| `DEVICE_PAIR_LIMIT` | `20` | Pair attempts per IP per window. |
| `DEVICE_PAIR_WINDOW_SECONDS` | `3600` | Pair window. |
| `DEFAULT_POLLING_INTERVAL_MINUTES` | `15` | Polling interval assigned to new devices. |
| `MIN_POLLING_INTERVAL_MINUTES` | `15` | Minimum allowed interval. Android WorkManager enforces a similar floor. |
| `MAX_POLLING_INTERVAL_MINUTES` | `1440` | Maximum allowed interval. |
| `DEVICE_ONLINE_WINDOW_MINUTES` | `20` | How long after a heartbeat a device is considered online. |
| `DEVICE_TOKEN_PREFIX` | `tfd_` | Prefix on device tokens. |
| `API_KEY_PREFIX` | `tf_live_` | Prefix on workspace API keys. |

## Messages

| Variable | Default | Purpose |
| --- | --- | --- |
| `MESSAGE_LEASE_SECONDS` | `1800` | How long a phone may hold a claimed message before it becomes `failed/lease_expired`. |
| `MAX_DELIVERY_ATTEMPTS` | `3` | Delivery attempts allowed for a message. |
| `MESSAGE_BATCH_SIZE` | `50` | Messages returned per device poll. |
| `MAX_MESSAGE_LENGTH` | `4096` | Maximum outbound body length. |
| `PENDING_MESSAGE_LIMIT` | `1000` | Maximum queued messages per workspace. |
| `RETRY_BACKOFF_SECONDS` | `60` | Backoff for retryable carrier/network errors. |
| `PUBLIC_SEND_LIMIT` | `60` | `/v1/messages` sends per API key per window. |
| `PUBLIC_SEND_WINDOW_SECONDS` | `60` | Public send window. |
| `WEB_SEND_LIMIT` | `60` | Dashboard sends per workspace per window. |
| `WEB_SEND_WINDOW_SECONDS` | `60` | Dashboard send window. |
| `PAIRING_CREATE_LIMIT` | `30` | Pairing codes per workspace per window. |
| `PAIRING_CREATE_WINDOW_SECONDS` | `3600` | Pairing-code window. |
| `API_KEY_CREATE_LIMIT` | `20` | API keys per user per window. |
| `API_KEY_CREATE_WINDOW_SECONDS` | `3600` | API-key window. |
| `WORKSPACE_CREATE_LIMIT` | `5` | Workspaces per user per window. |
| `WORKSPACE_CREATE_WINDOW_SECONDS` | `3600` | Workspace window. |

## Production checklist

- `ENVIRONMENT=production`.
- `APP_SECRET` is random and at least 32 characters.
- `SECURE_COOKIES=true`.
- `PUBLIC_BASE_URL` and `WEB_BASE_URL` use `https://`.
- `TRUSTED_HOSTS` lists only the real hostnames.
- `CORS_ORIGINS` is empty for same-origin, or an explicit HTTPS list.
- A real email backend, or `ALLOW_CONSOLE_EMAIL=true` with protected logs.
- Postgres is not reachable from the internet.
- A backup and restore drill has been tested.

See [Operations](/docs/operations/) for the rest of the runbook.
