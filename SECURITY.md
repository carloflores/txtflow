# Security policy

TxtFlow handles SMS content, device credentials, and account access. Please report
vulnerabilities privately.

- Email: **hello@carlodflores.me**
- Do not open a public issue for a vulnerability.
- Include steps to reproduce, affected component, and impact.

## Scope

- API authentication, session handling, CSRF, and tenant isolation
- Device pairing, device tokens, and revocation
- API keys and device protocol
- Message delivery state transitions and replay behavior
- Plugin sandbox, manifest validation, record isolation, and permissions
- Android gateway permissions, token storage, and update path
- Self-hosting defaults in `deploy/selfhost/`

## Out of scope

- SMS carrier restrictions and SIM blocking
- Android OEM battery optimizations
- Google Play Protect warnings for sideloaded APKs
- Misconfiguration of a self-hosted instance after setup

## Disclosure

We aim to acknowledge reports within 3 business days and to publish a fix or
mitigation as soon as practical. Please give us a reasonable window before public
disclosure.

## Deployment hardening

The API refuses to start in production unless the critical settings are safe. Use
this checklist for every deployment:

- Set `ENVIRONMENT=production`, a random 32+ character `APP_SECRET`, and
  `SECURE_COOKIES=true`.
- Serve the API, dashboard, pairing links, and download page over HTTPS. Use a
  reverse proxy that overwrites `X-Forwarded-For`; set `TRUST_PROXY_HEADERS=true`
  and `TRUSTED_PROXY_HOPS` to the exact number of proxies.
- Set `TRUSTED_HOSTS` to the real hostnames and `CORS_ORIGINS` to explicit
  origins. Wildcards are rejected in production.
- Use `EMAIL_BACKEND=resend` with `RESEND_API_KEY` when possible. The console
  backend requires `ALLOW_CONSOLE_EMAIL=true`; it prints verification and reset
  links to logs, so protect those logs.
- Enforce a request body limit at the proxy (for example 64 KiB, and 2 MB for
  `/api/plugins`) in addition to the API limits, and set sane header/read
  timeouts.
- Run PostgreSQL with a dedicated least-privilege user, encrypted backups, and
  tested restores. Do not expose Postgres to the internet.
- Use a shared rate limiter before running multiple API workers; the built-in
  limiter is per process.
- Keep `SIGNUP_MODE=first_user` or `closed` after the first account unless you
  intend to allow public registration.
- Revoke API keys and device tokens that are no longer used. Rotate `APP_SECRET`
  if it is exposed; this invalidates outstanding pairing codes and CSRF tokens.
- Serve the dashboard with the security headers in `apps/web/nginx.conf` (CSP,
  frame denial, HSTS at Caddy, nosniff, no-referrer). Plugin assets are the one
  intentional exception: they are sandboxed same-origin frames with a dedicated
  CSP, and the proxy location must not re-add frame denial or a conflicting CSP.
- Treat plugin installation as trusting that plugin's code with its declared
  permissions. The sandbox blocks cookie/DOM access and direct fetch/XHR/WebSocket
  requests, but an installed plugin can use granted actions such as `messages:send`.
  Review permissions before installing shared bundles.
- Build Android releases only with the protected release key. Release builds fail
  instead of falling back to the debug key. Back up the keystore and passwords
  separately, and keep `android/key.properties` out of Git.
- Keep `android:allowBackup="false"` and cleartext HTTP disabled in release
  builds. The debug manifest enables HTTP only for local emulator testing.
- Review logs for tokens, OTPs, phone numbers, and message bodies. The API does
  not echo submitted values in validation errors, and the gateway logs no message
  contents.

## Reporting a regression

If a fix regresses, include the affected endpoint or app screen, the expected
protection, and reproduction steps. Security fixes should include a regression test
where practical.
