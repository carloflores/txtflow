---
title: License and project
description: TxtFlow's open-source licenses, what they cover, and where to contribute or report a security issue.
---

TxtFlow uses component-specific licenses so the server stays open while the
Android app remains easy to reuse.

| Component | License | File |
| --- | --- | --- |
| Server, API, dashboard, and deployment assets | AGPL-3.0-or-later | `LICENSE` |
| Android gateway and shared contracts | Apache-2.0 | `apps/gateway/LICENSE` |
| Documentation and site content | CC BY 4.0 | `apps/site/LICENSE` |

## What this means

- **Self-hosting is unrestricted.** You can run TxtFlow for yourself or your
  organization without paying or publishing changes.
- **The server stays open.** If you offer a modified TxtFlow server as a network
  service, the AGPL requires you to publish the corresponding source under the
  same license.
- **The Android app is easy to inspect and reuse.** Apache-2.0 includes a patent
  grant and is compatible with the Flutter ecosystem.
- **Docs can be shared with attribution.** CC BY 4.0 lets you reuse and adapt the
  documentation with credit.

This page is a plain-language summary, not legal advice. The license files are the
authoritative terms.

## Third-party notices

TxtFlow depends on FastAPI, SQLAlchemy, Alembic, Pydantic, Uvicorn, Vue, Vite,
Flutter, and other packages. Their licenses remain with their respective projects.

The Android gateway includes a modified copy of the `telephony` Flutter plugin
(MIT) in `apps/gateway/packages/s_telephony`. TxtFlow's changes add SIM-aware
sending, sent/delivered status callbacks, and remove writes to the system SMS
provider. The plugin's license and attribution are included with the source.

## Trademarks

The TxtFlow name, logo, and site design identify the project. Forking the code is
allowed by the licenses; presenting a fork as the official TxtFlow project is not.
See [LICENSING.md](https://gitlab.com/twoeight/txtflow/-/blob/main/LICENSING.md)
for the project's trademark and branding position.

## Contributing

- Read [CONTRIBUTING.md](https://gitlab.com/twoeight/txtflow/-/blob/main/CONTRIBUTING.md) before opening a merge request.
- Use the GitLab issue tracker for bugs and feature proposals.
- Keep changes focused, add tests, and update the docs when behavior changes.
- Follow the code of conduct.

Source: [gitlab.com/twoeight/txtflow](https://gitlab.com/twoeight/txtflow)

## Security

Do not open a public issue for a vulnerability. Email `hello@carlodflores.me`
privately with reproduction steps, impact, and the affected component. See the
[repository's security policy](https://gitlab.com/twoeight/txtflow/-/blob/main/SECURITY.md)
for scope and disclosure guidance.

## Related pages

- [Self-hosting quickstart](/docs/self-hosting/)
- [Operations](/docs/operations/)
- [Security model](/docs/security/)
