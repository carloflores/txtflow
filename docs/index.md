# TxtFlow documentation

TxtFlow turns an Android phone into an SMS gateway and gives non-technical users
a web dashboard to run it.

> Status: the platform loop works end-to-end — accounts, workspaces, QR pairing,
> delivery pipeline, API keys, onboarding, devices, messages, and the thin Android
> gateway. Next: signed APK release, updates, and full documentation.

## Start here

- [Architecture](architecture.md) — how the platform is split and why.
- [Roadmap](roadmap.md) — milestones from platform foundation to public beta.
- [Decisions](decisions.md) — the product and technical choices that shape the build.
- [Contributing](../CONTRIBUTING.md)
- [Security](../SECURITY.md)

## The two users

**Non-technical users** sign up, install one Android app, scan a QR code, and send
their first SMS from the web. They never see an API URL, token, header, or webhook
configuration. The web dashboard is the product.

**Developers** create an API key, send messages through a documented HTTP API, and
receive signed webhook events. The same platform powers both experiences.

## Repository

```text
apps/api      FastAPI control plane (current focus)
apps/web      Vue dashboard
apps/gateway  Flutter gateway app (package app.txtflow.gateway)
docs          Documentation
deploy        Development and production deployment assets
```

## Docs site

The documentation is plain Markdown for now so it can be reviewed in pull requests.
It will be wrapped in a VitePress site before the public beta. Keep pages short,
task-oriented, and written for the audience of the page.
