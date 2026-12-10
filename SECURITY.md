# Security policy

TxtFlow handles SMS content, device credentials, and account access. Please
report vulnerabilities privately.

- Email: **security@txtflow.local** (replace with the real address before launch)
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
