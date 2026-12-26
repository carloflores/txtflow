# TxtFlow contributor documentation

TxtFlow turns an Android phone into a self-hosted SMS gateway and gives
non-technical users a web dashboard to run it.

> Status: the platform loop works end-to-end — accounts, workspaces, QR pairing,
> delivery pipeline, API keys, onboarding, devices, messages, the sandboxed
> plugin system, the thin Android gateway, and a self-hosting bundle. The public
> site is in `apps/site`.

## Start here

- [Architecture](architecture.md) — how the platform is split and why.
- [Plugins](plugins.md) — manifests, sandbox SDK, store, and the Contacts plugin.
- [Roadmap](roadmap.md) — current milestones and out-of-scope work.
- [Decisions](decisions.md) — the product and technical choices that shape the build.
- [Release process](release.md) — signing and publishing the Android gateway.
- [Contributing](../CONTRIBUTING.md)
- [Security](../SECURITY.md)

## The two users

**Non-technical users** deploy an instance, install one Android app, scan a QR
code, and send their first SMS from the web. They never see an API URL, token, or
webhook configuration. The web dashboard is the product.

**Developers** create an API key, send messages through a documented HTTP API, and
build against the device protocol. The same platform powers both experiences.

## Repository

```text
apps/api      FastAPI control plane
apps/web      Vue dashboard
apps/site     Astro + Starlight landing, docs, and download page
apps/gateway  Flutter gateway app (package app.txtflow.gateway)
docs          Contributor documentation
deploy        Development and self-hosting deployment assets
```

## Where docs live

- **Public documentation** is Markdown in
  `apps/site/src/content/docs/docs/`. It is rendered by Starlight at
  <https://txtflow.carlodflores.me/docs/>.
- **Contributor documentation** is this `docs/` directory. It is reviewed in the
  repository and does not deploy publicly.

Keep public pages short and task-oriented. Keep architecture and decision records
in this directory.

## Deployment shapes

- **Development:** Postgres in Docker, API on the host, Vite dashboard and site.
- **Self-hosting:** `deploy/selfhost/` runs Postgres, the API, Nginx, and Caddy on
  one server. This is the supported production shape.
- **Public site:** static Astro build on Vercel.
