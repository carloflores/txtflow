---
title: Self-hosting quickstart
description: Deploy the full TxtFlow control plane with Docker Compose, Postgres, and automatic HTTPS.
---

This is the supported deployment. One Docker Compose bundle runs Postgres, the
FastAPI control plane, the Vue dashboard, and Caddy for automatic TLS.

## What you need

- A Linux server with at least 2 GB of RAM and 10 GB of disk.
- Docker Engine 24+ with the Compose v2 plugin.
- A domain you control, with an `A` (and optionally `AAAA`) record pointing at the
  server.
- Ports `80` and `443` open in the firewall. Caddy needs both to issue and renew
  certificates.
- An Android phone running Android 8 or newer with an active SIM that can send and
  receive SMS.
- An email address for Let's Encrypt notices.

You do **not** need a second phone, a developer account, a credit card, or a
managed database.

## 1. Point DNS at the server

Create an `A` record for your chosen hostname, for example
`sms.example.com`, and point it at the server's public IPv4 address. If the server
has IPv6, add an `AAAA` record too.

Wait until `dig +short sms.example.com` returns the server address before starting
Caddy. Certificate issuance will fail if DNS is not ready.

## 2. Clone and configure

```bash
git clone https://gitlab.com/twoeight/txtflow.git
cd txtflow/deploy/selfhost
cp .env.example .env
```

Generate the two required secrets:

```bash
openssl rand -hex 32   # APP_SECRET
openssl rand -hex 24   # POSTGRES_PASSWORD
```

Edit `.env` and set at least:

```dotenv
TXTFLOW_DOMAIN=sms.example.com
ACME_EMAIL=you@example.com
APP_SECRET=<paste the 32-byte hex value>
POSTGRES_PASSWORD=<paste the 24-byte hex value>
```

`TXTFLOW_DOMAIN` is only the hostname, without `https://` or a trailing slash. The
API derives `PUBLIC_BASE_URL` and `WEB_BASE_URL` from it.

:::note
The default email backend is `console`. Verification and password-reset links are
printed to the API container logs. That is fine for a single-admin instance. For a
real SMTP or Resend setup, see [Configuration](/docs/configuration/#email).
:::

## 3. Start the stack

```bash
docker compose up -d --build
```

The first build takes a few minutes. The API container waits for Postgres, runs the
Alembic migrations, and starts Uvicorn. Caddy requests a certificate as soon as the
containers are healthy.

Check status and logs:

```bash
docker compose ps
docker compose logs -f api
```

Wait for `Application startup complete` and a healthy API, then verify:

```bash
curl https://sms.example.com/health-check
```

The response is `OK`.

## 4. Create the first account

Open `https://sms.example.com` in a browser. The dashboard's login page links to
account creation while the instance has no accounts.

The first account bootstraps the instance. After it is created, `SIGNUP_MODE`
stays at its default `first_user` and public signup is closed. You can reopen it
temporarily by setting `SIGNUP_MODE=open` and restarting the API.

If email verification is enabled, the verification link is in the API logs:

```bash
docker compose logs api | grep verify
```

## 5. Install the Android gateway

1. Open **Connect phone** in the dashboard.
2. Download the signed APK from [GitLab Releases](https://gitlab.com/twoeight/txtflow/-/releases),
   or [build it from source](/docs/build-gateway/).
3. Scan the pairing QR, or enter the short code and your server URL manually.
4. Grant SMS and notification permissions. On Android 13 and newer, you may need
   to allow restricted settings for the sideloaded app first:
   [Allow restricted settings](/docs/android-app/#allow-restricted-settings).
5. Send a test message from **Messages**.

The pairing QR encodes your instance URL, so the phone only needs network access to
the same server. Local HTTP is accepted by debug builds only; the signed release app
requires HTTPS.

## 6. Create an API key

In the dashboard, open **API keys**, create a key, and copy it immediately. It is
shown once.

```bash
curl -X POST https://sms.example.com/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: first-test-1" \
  -d '{
    "to": "+639171234567",
    "body": "Hello from my self-hosted TxtFlow instance."
  }'
```

Read the [Public API](/docs/api/) for the full contract.

## What just got installed

| Service | Purpose |
| --- | --- |
| `caddy` | Terminates TLS, redirects HTTP, proxies the app. |
| `web` | Nginx serving the dashboard build and proxying API paths. |
| `api` | FastAPI control plane, migrations, scheduler-free workers. |
| `db` | PostgreSQL 16 with a persistent volume. |

Only Caddy is exposed to the internet. Postgres and the API stay on the internal
Docker network.

## Next steps

- [Configuration](/docs/configuration/) — email, signup policy, limits, and secrets.
- [Operations](/docs/operations/) — backups, upgrades, logs, and recovery.
- [First message](/docs/getting-started/) — the dashboard and pairing flow in detail.
- [Troubleshooting](/docs/troubleshooting/) — DNS, TLS, pairing, and delivery issues.

## Updating

```bash
cd txtflow
git pull
cd deploy/selfhost
docker compose up -d --build
```

Migrations run automatically. Take a database backup first if the release notes
mention schema changes.

## Local evaluation

If you only want to try the app on your laptop, use the development setup in the
repository README:

```bash
make db-up
make api-install
make api-migrate
make api-run
```

Then run `apps/web` with `npm run dev`. The development setup accepts HTTP and does
not need a domain.
