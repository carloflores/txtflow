# TxtFlow

**Turn an Android phone into an SMS gateway you control. Self-host it, keep your
SIM, and send from a web dashboard or your own code.**

TxtFlow is a free, open-source SMS platform. A small Android app turns a phone and
its own SIM into a gateway. The web dashboard is the control plane: pair devices,
send messages, manage API keys, and inspect delivery.

The Android app is deliberately thin. It has no per-user API URL, token, header,
or webhook configuration. Pairing is a QR scan (or a short code), and all
configuration is server-driven. One build serves every self-hosted instance.
The same gateway can also pair with a provider-hosted app such as VetOps through
a one-time `txtflow://connect/v1` QR; see
[Provider integration](https://txtflow.carlodflores.me/docs/provider-integration/).

> **Status:** the platform loop is working end-to-end. The API provides accounts,
> workspaces, pairing, delivery claims/statuses, inbound dedupe, API keys, and a
> sandboxed plugin system. The web dashboard covers onboarding, devices, messages,
> API keys, and plugins. Contacts & Groups is the first official plugin, and the
> plugin studio builds new ones in the browser. Messages are threaded by number,
> with contact names supplied by the active contact-directory plugin. The thin Android
> gateway pairs by QR/code, syncs config, sends/receives SMS, and reports native
> delivery statuses. Signed APK releases and the public documentation site are in
> place. TxtFlow is self-hosted only; there is no hosted service.

## Why

Most Android SMS gateways are DIY tools: paste an API URL, a token, custom headers,
a webhook URL, and then keep a second copy of every message on the phone. That is
hard to set up, hard to support, and easy to get wrong.

TxtFlow separates the two jobs:

- **Web = control plane.** Onboarding, devices, messages, API keys, logs, and docs.
- **Android = gateway runtime.** Pairs once, syncs configuration, sends and
  receives SMS, reports status, and uploads diagnostics.

## Plugins

TxtFlow has an in-dashboard plugin store and studio. The first official plugin is
**Contacts & Groups**: a workspace address book with CSV import/export, groups,
and SMS to one contact or a whole group. Contact names also appear in the core
threaded Messages screen, and a contact's message action opens the conversation.

Plugins are manifests plus a sandboxed HTML/JS app. They get workspace-scoped
record storage and must declare permissions before they can send messages or read
gateways. Owners and admins can install bundled plugins, edit one in the browser,
export the bundle to share it, or import someone else's bundle.

Start with **Plugins → Store** for Contacts & Groups, or **Plugins → Create
plugin** for the studio. Full reference: [`docs/plugins.md`](docs/plugins.md).

## Self-host in one stack

```bash
git clone https://gitlab.com/twoeight/txtflow.git
cd txtflow/deploy/selfhost
cp .env.example .env
# set TXTFLOW_DOMAIN, ACME_EMAIL, APP_SECRET, POSTGRES_PASSWORD
docker compose up -d --build
```

Caddy obtains TLS automatically. Open `https://your-domain.example`, create the
first account, and pair a phone. Public signup closes after the first account by
default.

Full guide: <https://txtflow.carlodflores.me/docs/self-hosting/>

## Repository layout

```text
apps/
  api/          FastAPI control plane
  web/          Vue dashboard
  site/         Astro + Starlight landing, docs, and download page
  gateway/      Flutter Android gateway (package app.txtflow.gateway)
    examples/   Runnable provider reference server
packages/
  contracts/    OpenAPI, device protocol, shared schemas
docs/           Contributor and architecture documentation
deploy/         Development and self-hosting deployment assets
scripts/        Release and maintenance scripts
```

## Local development

Requirements: Python 3.12+, Node 22+, Docker, and optionally Flutter/Android
tooling for the gateway.

```bash
# 1. Start Postgres
make db-up

# 2. Configure and install the API
cp .env.example .env
make api-install
make api-migrate

# 3. Run the API
make api-run
```

In separate terminals:

```bash
make web-install
make web-dev        # http://localhost:5173

make site-install
make site-dev       # http://localhost:4321
```

API docs: <http://localhost:8000/api/docs> (enable with `ENABLE_API_DOCS=true`).

Health: <http://localhost:8000/api/health>

## Development commands

```bash
make api-install      # create venv and install dependencies
make api-migrate      # run Alembic migrations
make api-test         # run API tests
make api-lint         # ruff check + format check
make api-run          # uvicorn
make web-dev          # dashboard
make site-dev         # landing + docs
make selfhost-up      # production bundle from deploy/selfhost
```

## Documentation

- Public docs: <https://txtflow.carlodflores.me/docs/>
- Plugins and SDK: [`docs/plugins.md`](docs/plugins.md)
- Architecture and decisions: [`docs/`](docs/)
- Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Security: [`SECURITY.md`](SECURITY.md)
- Licensing: [`LICENSING.md`](LICENSING.md)

## License

- Platform server, dashboard, and deployment assets: AGPL-3.0-or-later
  (see [`LICENSE`](LICENSE))
- Android gateway and contracts: Apache-2.0
  (see [`apps/gateway/LICENSE`](apps/gateway/LICENSE))
- Documentation and site content: CC BY 4.0
  (see [`apps/site/LICENSE`](apps/site/LICENSE))

TxtFlow is free to use and self-host. There is no hosted lock-in because there is
no hosted service.
