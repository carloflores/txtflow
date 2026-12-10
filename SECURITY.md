# Security policy

TxtFlow handles SMS content, device credentials, and account access. Please
report vulnerabilities privately.

- Email: **hello@carlodflores.me**
- Do not open a public issue for a vulnerability.
- Include steps to reproduce, affected component, and impact.

## Scope

- API authentication, session handling, CSRF, tenant isolation
- Device pairing, device tokens, and revocation
- API keys and webhook signing
- Message delivery state transitions and replay behavior
- File uploads and document downloads
- Android gateway permissions, token storage, and update path

## Out of scope

- SMS carrier restrictions and SIM blocking
- Android OEM battery optimizations
- Google Play Protect warnings for sideloaded APKs

## Disclosure

We aim to acknowledge reports within 3 business days and to publish a fix or
mitigation as soon as practical. Please give us a reasonable window before public
disclosure.

## Deployment hardening

The API refuses to start in production unless the critical settings are safe.
Use this checklist for every deployment:

- Set `ENVIRONMENT=production`, a random 32+ character `APP_SECRET`, and
  `SECURE_COOKIES=true`.
- Serve the API, web app, pairing links, and download page over HTTPS. Use a
  reverse proxy that overwrites `X-Forwarded-For`; set `TRUST_PROXY_HEADERS=true`
  and `TRUSTED_PROXY_HOPS` to the exact number of proxies.
- Set `TRUSTED_HOSTS` to the real hostnames and `CORS_ORIGINS` to explicit
  origins. Wildcards and the console email backend are rejected in production.
- Use `EMAIL_BACKEND=resend` with `RESEND_API_KEY`; console email would print
  verification and reset tokens to logs.
- Enforce a request body limit at the proxy (for example 64 KiB) in addition to
  `MAX_REQUEST_BODY_BYTES`, and set sane header/read timeouts.
- Run PostgreSQL with a dedicated least-privilege user, TLS where the database is
  remote, encrypted backups, and tested restores.
- Use Redis or another shared rate limiter before running multiple API workers;
  the built-in limiter is per process.
- Revoke API keys and device tokens that are no longer used. Rotate
  `APP_SECRET` if it is exposed; this also invalidates outstanding pairing codes.
- Serve the web build with the headers in `apps/web/public/_headers` (CSP,
  frame denial, HSTS, nosniff, no-referrer).
- Build Android releases only with the protected release key. Release builds now
  fail instead of falling back to the debug key. Back up the keystore and
  passwords separately, and keep `android/key.properties` out of Git.
- Keep `android:allowBackup="false"` and cleartext HTTP disabled in release
  builds. The debug manifest enables HTTP only for local emulator testing.
- Review logs for tokens, OTPs, phone numbers, and message bodies. The API no
  longer echoes submitted values in validation errors, and the gateway logs no
  message contents.

## Reporting a regression

If a fix regresses, include the affected endpoint or app screen, the expected
protection, and reproduction steps. Security fixes should include a regression
test where practical.
