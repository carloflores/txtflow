## Where TxtFlow is today

TxtFlow is in an early public beta. The core loop is working:

- Accounts, email verification, password reset, and sessions.
- Personal workspaces and tenant isolation.
- QR/short-code pairing with per-device tokens.
- Server-driven polling and preferred SIM configuration.
- Device heartbeats, SIM/battery/network/permission metadata.
- Outbound SMS from the dashboard and public API.
- At-most-once delivery with leases and visible failures.
- Inbound SMS forwarding and local notifications.
- API keys with send/read scopes.
- Signed Android release, download page, checksums, and a responsive dashboard.

## Being built next

These are the active priorities, in order:

1. **In-app updates and release metadata.** Expose the latest version to the
   gateway so it can show an update banner and enforce a minimum version.
2. **Background reliability.** FCM wake-ups or an optional foreground service to
   reduce the 15-minute background gap.
3. **Contacts and groups.** Import contacts, tags, custom fields, and simple
   recipient lists.
4. **Templates and schedules.** Reusable message templates, variables, and
   scheduled sends.
5. **Server-side webhooks.** Signed delivery, retries, delivery logs, and replay.
6. **Automations.** Keyword and field-based replies with a simple rule builder.
7. **Teams.** Invites, roles, shared devices, and audit history.
8. **Self-hosting.** A documented Docker Compose deployment and upgrade path.

## Deliberately not planned

- **iOS gateway.** iOS does not allow background SMS sending. The gateway is
  Android-only. The web dashboard works on any modern browser.
- **MMS.** TxtFlow handles SMS, not picture or group messaging.
- **Bulk marketing blasts.** The platform is for operational and transactional
  SMS. High-volume marketing violates carrier terms and creates abuse risk.
- **Google Play distribution.** Google Play restricts SMS gateway apps. TxtFlow
  ships a signed APK with checksums and an install guide.
- **A Twilio-style carrier link.** TxtFlow uses the user's own SIM. It does not
  provide virtual numbers.

## How to follow progress

The repository's roadmap and release notes are the source of truth. The download
page shows the current release and checksums. Documentation pages that describe
future features are marked as planned rather than current.

## Feedback

If a feature is missing, tell us what workflow you are trying to run. The most
useful requests describe the job, the current workaround, and why it is painful.
Send feedback to `hello@carlodflores.me`.
