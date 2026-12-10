# TxtFlow web dashboard

Vue 3 + Vite control plane for the TxtFlow platform.

## Run locally

```bash
npm install
npm run dev
```

The Vite dev server proxies `/api/`, `/v1/`, `/device/`, and `/health-check` to the
FastAPI server on `http://127.0.0.1:8000`. Start the API from `apps/api` first.

## Implemented in the first slice

- Sign up, login, email verification, password reset.
- Personal workspace shell.
- Onboarding with QR/short-code pairing and live device status.
- Device list with status, SIMs, battery, app version, polling interval, preferred
  SIM, rename, and removal.
- Message compose, inbound/outbound lists, status, and retry.
- API key creation, one-time key reveal, and revocation.
- Public landing, installation status, and quickstart docs.

## Build

```bash
npm run build
```

`vue-tsc` runs before Vite, so type errors fail the build.

