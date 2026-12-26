# TxtFlow dashboard

Vue 3 + Vite control plane for a self-hosted TxtFlow instance. The public landing
page, documentation, and Android download page live in `apps/site` and deploy
separately to Vercel.

## Run locally

Start the API first from `apps/api`, then:

```bash
npm install
cp .env.example .env
npm run dev
```

The Vite dev server proxies `/api/`, `/v1/`, `/device/`, and `/health-check` to
the FastAPI server on `http://127.0.0.1:8000`.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `VITE_SITE_URL` | `http://localhost:4321` in dev, `https://txtflow.carlodflores.me` in production | Public site used for docs, install guide, and download links. |

## Routes

The dashboard owns authentication and the workspace:

- `/login`, `/signup`, `/verify-email`, `/forgot-password`, `/reset-password`
- `/onboarding`
- `/dashboard`, `/devices`, `/messages`, `/api-keys`
- `/plugins`, `/plugins/studio`, `/plugins/:pluginId/:page?`

Public marketing, docs, and download pages are not part of this app. The site URL
is configurable so forks can point at their own docs deployment.

`/signup` is visible only when the API reports signup as open. A fresh instance
allows the first account and then closes public signup.

## Plugins

The plugin store and studio live in this app. Plugin UIs are **not** Vue routes:
they are served by the API from `/api/plugins/<id>/assets/...` and embedded in a
sandboxed iframe. The host page talks to them through `src/services/pluginBridge.ts`
and the postMessage SDK served by the API. Sidebar entries come from installed
enabled plugin manifests via `pluginState`.

The studio edits a manifest plus text files and previews the result. See
[`docs/plugins.md`](../../docs/plugins.md) for the manifest and SDK reference.

The device page reads `public/releases/android.json` to show an update notice. The
repository release script updates it alongside the public site manifest.

## Build

```bash
npm run build
```

`vue-tsc` runs before Vite, so type errors fail the build. The production image is
built from `Dockerfile` and served by Nginx; see `deploy/selfhost/`.
