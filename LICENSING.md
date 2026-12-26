# Licensing

TxtFlow uses component-specific licenses so the server stays open while the
Android app remains easy to reuse.

| Component | License | File |
| --- | --- | --- |
| `apps/api`, `apps/web`, and server-side platform code | AGPL-3.0-or-later | `LICENSE` |
| `apps/gateway` (Android app) and `packages/contracts` | Apache-2.0 | `apps/gateway/LICENSE` |
| `apps/site` documentation and site content | CC BY 4.0 | `apps/site/LICENSE` |
| `docs/` contributor documentation | CC BY 4.0 | `docs/LICENSE` |

## Why AGPL for the server?

The server should stay open even when someone offers a modified version as a
network service. If you run a modified TxtFlow server for others, the AGPL requires
you to publish the corresponding source under the same license. Self-hosting is
unrestricted.

## Why Apache-2.0 for the gateway?

The Android app should be easy to inspect, fork, and redistribute. Apache-2.0
includes a patent grant and is compatible with the Flutter ecosystem.

## Trademarks

The TxtFlow name, logo, and site design identify the project. Forking the code is
allowed by the licenses; presenting a fork as the official TxtFlow project is not.

## Third-party notices

See `NOTICE`. The Android gateway depends on Flutter packages and a modified
telephony plugin; their licenses are included with the gateway source.
