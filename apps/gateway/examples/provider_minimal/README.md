# Minimal Provider Server

A zero-framework, in-memory reference provider for the TxtFlow provider
connection protocol v1. It simulates the APIs a VetOps-style application must
host so TxtFlow Gateway can be configured by scanning a single QR code.

> This server is for local development and contract testing. It stores everything
> in memory, never expires old connections, and exposes demo-only admin endpoints.

## Run

```bash
cd apps/gateway/examples/provider_minimal
npm install
npm start
```

Open <http://localhost:3000>, generate a pairing QR, then scan it from
**TxtFlow Gateway → Scan pairing QR**.

### Connecting a real Android device

Release builds require HTTPS. Debug builds accept HTTP only on loopback hosts.
Use one of these local options:

- Android emulator: start with
  `PUBLIC_BASE_URL=http://10.0.2.2:3000 npm start`.
- Physical device with USB: run `adb reverse tcp:3000 tcp:3000`, then start with
  `PUBLIC_BASE_URL=http://localhost:3000 npm start`.
- Otherwise expose the server through an HTTPS tunnel and set `PUBLIC_BASE_URL`
  to that HTTPS URL.

## Endpoints

- `POST /txtflow/v1/pair` — exchange a one-time code for a connection manifest.
- `GET /txtflow/v1/gateway/:id/messages` — return queued outbound SMS.
- `POST /txtflow/v1/gateway/:id/inbound` — accept an inbound SMS report.
- `POST /txtflow/v1/gateway/:id/message/status` — accept a delivery status update.
- `GET /txtflow/v1/gateway/:id/health-check` — optional health check.
- `POST /txtflow/v1/gateway/:id/heartbeat` — optional device heartbeat.
- `POST /txtflow/v1/webhook/:id` — optional best-effort event receiver.

## Test

```bash
npm test
```

The test creates a pairing code, exchanges it, pulls an outbound message, reports
inbound and status updates, verifies a webhook event, and checks that a pairing
code cannot be used twice.
