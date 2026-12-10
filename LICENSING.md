# Licensing

TxtFlow uses component-specific licenses so the server stays open while the
Android app remains easy to reuse.

| Component | License | File |
| --- | --- | --- |
| `apps/api` and server-side platform code | AGPL-3.0-or-later | `LICENSE` |
| `apps/gateway` (Android app) and `packages/contracts` | Apache-2.0 | `apps/gateway/LICENSE` |
| `docs` | CC BY 4.0 | `docs/LICENSE` |

## Why AGPL for the server?

The hosted service should stay open. If someone offers a modified TxtFlow server
as a service, they must publish their changes under the same license. Self-hosting
is unrestricted.

## Why Apache-2.0 for the gateway?

The Android app should be easy to inspect, fork, and redistribute. Apache-2.0
includes a patent grant and is compatible with the Flutter ecosystem.

## Third-party notices

See `NOTICE`. The Android gateway depends on Flutter packages and a modified
telephony plugin; their licenses are included when the gateway source is added.
