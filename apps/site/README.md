# TxtFlow site

Landing page, documentation, and Android download page for TxtFlow. Built with
Astro and Starlight, deployed as static files.

## Local development

```bash
npm install
npm run dev
```

The site runs at `http://localhost:4321`. Docs are served under `/docs/`.

## Build

```bash
npm run build
npm run preview
```

The static output is in `dist/`.

## Deploy to Vercel

The official site is deployed at <https://txtflow.carlodflores.me> from the
`txtflow-site` Vercel project.

For a new project:

- Import the repository in Vercel.
- Set **Root Directory** to `apps/site`.
- Framework preset: **Astro**.
- Install command: `npm ci`.
- Build command: `npm run build`.
- Output directory: `dist`.
- Node.js version: 22.12 or newer.

For the existing project, link once and deploy:

```bash
cd apps/site
vercel link --project txtflow-site
vercel deploy --prod
```

The `.vercel/` directory is local-only and git-ignored. To deploy from the
repository root instead, the root `vercel.json` runs `cd apps/site && npm ci`,
builds the site, and serves `apps/site/dist`.

The most common failure is a deployment that shows an Astro default 404 at `/`.
That means Vercel is not serving `dist/index.html`; check Root Directory and
Output Directory, then trigger a fresh deployment. The custom 404 says
“That page is not here.” — if you see the Astro logo instead, the deployed build
is not this site.

No environment variables are required. Update the canonical URL, sitemap, and
social metadata in `astro.config.mjs` and `src/consts.ts` if the domain changes.

`vercel.json` adds security headers for every route.

## Structure

```text
src/pages/index.astro        Landing page
src/pages/download.astro     Android release page
src/pages/404.astro          Custom 404
src/content/docs/docs/       Starlight docs (served at /docs/)
src/data/android-release.json
src/layouts/SiteLayout.astro
src/components/              Header, footer, icons
src/styles/theme.css         Landing design and motion
src/styles/starlight.css     Starlight theme overrides
```

## Content rules

- Self-hosting is the only supported deployment. Do not add hosted signup, beta,
  or pricing copy.
- API examples use `https://sms.example.com` as the instance placeholder.
- Keep the docs task-oriented and link to the relevant runbook.
- Update `src/data/android-release.json` through `scripts/release_apk.sh`; do not
  commit APKs.
