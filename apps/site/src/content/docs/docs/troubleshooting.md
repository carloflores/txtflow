---
title: Troubleshooting
description: Fast answers for deployment, connection, pairing, permissions, delivery, and API issues.
---

## Start with the symptom

| Symptom | Most likely cause | Go to |
| --- | --- | --- |
| Dashboard or API is unreachable | DNS, Caddy, ports, containers | [Deployment](#deployment) |
| Certificate is not issued | DNS not ready, ports 80/443 blocked | [Deployment](#deployment) |
| Cannot install the APK | Unknown apps blocked, Play Protect, storage | [Installation](#installation) |
| Pairing code rejected | Code used or expired | [Pairing](#pairing) |
| App says it cannot reach the server | Wrong URL, offline, HTTP/HTTPS, trusted host | [Connection](#connection) |
| Dashboard shows no device | No heartbeat yet, token revoked | [Connection](#connection) |
| Message stays queued | No gateway, service paused, SMS permission | [Queued messages](#queued-messages) |
| Message stays "Sending" | Claimed but no result reported | [Stuck messages](#stuck-messages) |
| Delivered never appears | Carrier did not send a delivery report | [Delivery reports](#delivery-reports) |
| Inbound SMS missing | Permission, app killed, service paused | [Inbound SMS](#inbound-sms) |
| SMS permission is greyed out | Android restricted settings for sideloaded apps | [Restricted settings](#restricted-settings) |
| API returns 401 | Missing/revoked key, wrong header | [API errors](#api-errors) |
| API returns 429 | Rate limit | [API errors](#api-errors) |

## Deployment

### The dashboard or API is unreachable

Run these from `deploy/selfhost/`:

```bash
docker compose ps
docker compose logs caddy
docker compose logs api
curl -I http://<your-domain>
```

Check:

- The DNS `A`/`AAAA` record points at the server.
- Ports `80` and `443` are open in the firewall and provider security group.
- `TXTFLOW_DOMAIN` has no scheme, path, or trailing slash.
- Only one process is using port 80 or 443.
- Postgres is healthy: `docker compose logs db`.

### Caddy cannot issue a certificate

- Wait for DNS to propagate; `dig +short <your-domain>` must return the server.
- Make sure port 80 is reachable from the public internet; Caddy uses it for the
  HTTP challenge.
- If you use Cloudflare or another proxy, set the record to DNS-only until the
  certificate is issued, or configure a DNS challenge.
- Check rate limits if you have retried many times.
- Inspect `docker compose logs caddy` for the exact ACME error.

### The API container restarts

- Read `docker compose logs api`.
- A production validator error means an unsafe env value. Fix `.env`.
- A database error means Postgres is not ready or the password changed.
- A migration error means the schema is in an unexpected state. Restore a backup
  before retrying.

### Emails are not arriving

The default backend prints links to the API log:

```bash
docker compose logs api | grep -E "verify|reset"
```

For Resend, check the API key, verified sending domain, and `EMAIL_FROM`.

## Installation

### "App not installed"

- Confirm Android 8 or newer.
- Free storage and try again.
- Allow your browser or Files app to install unknown apps.
- Delete the partial download and download the APK again.
- Check the SHA-256 and signing certificate on the [download page](/download/).

### Play Protect blocks it

Play Protect may warn about a sideloaded SMS app. Verify the APK first. If the
install is blocked, use the "Install anyway" or "More details" flow, or
temporarily allow the install from the browser. Do not disable Play Protect
permanently.

Some managed devices block sideloading by policy. TxtFlow cannot override an
organization's device management.

### The APK downloads but will not open

- Use the Files app to find the downloaded `.apk`.
- Ensure the download completed; the file should be roughly 70 MB for the
  universal 1.0.0 build.
- Verify the checksum.

## Pairing

### Code is invalid or expired

Pairing codes are single-use and expire after 10 minutes. Create a new code in
**Connect phone**. A used code cannot be reused.

### App cannot reach the server while pairing

- Use the exact server URL, including `http://` or `https://`.
- Android emulator: the host is `http://10.0.2.2:8000`.
- Production: use your instance's HTTPS domain.
- Ensure the server is reachable from the phone and `TRUSTED_HOSTS` includes the
  hostname or IP.
- If the server uses a self-signed certificate, Android will reject it. Use a
  trusted certificate or a local HTTP development instance.

### Pairing succeeds but the dashboard does not update

- Refresh the Onboarding page. The app polls pairing status every two seconds.
- Open **Devices** and refresh.
- Check the app's connection card for the workspace name.

## Connection

### The app shows "Cannot reach the server"

- Test the URL in the phone browser.
- Check Wi-Fi/mobile data and captive portals.
- Confirm the server is running.
- Check that the server's trusted hosts include the hostname used by the phone.
- If the token was revoked, re-pair. A revoked device receives `401`.

### The device is online but stale

The dashboard considers a device active for about 20 minutes after its last
heartbeat. If the service is paused on the phone, the device can remain visible
but will not claim messages.

### The phone changed networks or IP

That is fine. The app uses the server URL, not a fixed phone IP. If the server
URL changed (for example, a new domain), re-pair or update the app's server
connection.

## Permissions

### SMS permission is missing

The dashboard shows a permission warning. Open the app and grant SMS permission.
Then tap **Check now**. Without SMS permission, the app will not claim messages.

### Restricted settings

Android 13 and newer block sensitive settings for apps installed outside an app
store. From Android 15, SMS send and receive is included; some phone makers apply
the rule earlier. The symptom is an SMS switch that will not turn on, a message
that says **Restricted setting** or **App was denied access**, or a **Grant**
button that does nothing.

1. In the app, tap **Grant** next to **SMS send and receive** once and dismiss
   Android's message. This unlocks the menu option below.
2. Open **Settings → Apps → TxtFlow Gateway** (tap **See all apps** if needed).
   From the app, **Android app settings** in the menu opens the same page.
3. Tap the **More** (⋮) menu, then **Allow restricted settings**.
4. Confirm with your PIN, pattern, or biometric.
5. Return to the app, tap **Grant** next to **SMS send and receive**, then
   **Allow**.

If the option is still missing:

- Repeat step 1. Android adds the option only after it has shown the restriction
  message for this app.
- Confirm you are on TxtFlow Gateway's own App info page, not the browser or Files
  app that installed it.
- Some phone makers move the option. Search Settings for "restricted settings" or
  check the whole app info page.
- Managed devices can block it. Contact the device administrator; TxtFlow cannot
  override a device policy.

Allowing restricted settings does not grant SMS by itself; you still approve the
normal Android permission prompt. Only do this for an APK you verified against
the [download page](/download/) or built yourself. See
[Android app → Allow restricted settings](/docs/android-app/#allow-restricted-settings)
for the full walkthrough.

### Phone/SIM permission is missing

The gateway can still send using the default SIM, but it cannot report SIMs or
the phone number. The dashboard SIM list will be empty. Grant the permission and
refresh.

### Battery optimization

If messages are delayed when the screen is off:

1. Open the app's **Background reliability** row.
2. Allow TxtFlow to ignore battery optimization.
3. On Xiaomi, Oppo, Realme, Vivo, and similar devices, allow autostart and
   background activity in the OEM settings.
4. Keep the app installed; do not "force stop" it from Android settings.

### Notifications do not appear

Check the Android notification permission and the app's **Incoming SMS alerts**
switch. The app still forwards messages when notifications are disabled.

## Queued messages

A message stays `queued` when no device is claiming work.

Check:

- Is there a device under **Devices**?
- Is it online?
- Is the gateway service running in the app?
- Does the app have SMS permission?
- Is the message assigned to a different device? If you selected a specific
  gateway, only that gateway can claim it.
- Is the workspace over a queue limit? The API returns an error if the queue is
  full.

Tap **Check now** in the app, then refresh the dashboard.

## Stuck messages

A message shown as **Sending** was claimed by a phone but has not reported a
result.

What happens next:

1. The platform waits for the device's report.
2. If the lease (30 minutes by default) expires, the message becomes
   `failed/lease_expired`.
3. It is not silently sent again.
4. Use **Retry** to create a new message after checking the phone.

If the phone is alive but the status is delayed, tap **Check now** to drain the
local status outbox.

## Delivery reports

`sent` does not mean the recipient received the message. It means Android handed
the SMS to the radio.

`delivered` requires a carrier delivery report. Some carriers do not provide
them. If your messages stay `sent` but the recipient receives them, the carrier
is not sending reports. This is not a TxtFlow bug.

## Inbound SMS

If incoming SMS does not appear:

- Confirm the app has SMS permission.
- Confirm the gateway service is running.
- Confirm the app is paired and the token has not been revoked.
- Open the app and tap **Check now**.
- Check the app's Activity log for "Inbound SMS forwarded" or a queued message.
- If the phone was offline, wait for it to reconnect; the inbound outbox retries.
- Remember: TxtFlow only handles messages received while it is installed,
  paired, permissioned, and connected. It does not import old SMS history.

## API errors

### 401 Unauthorized

- The `Authorization` header is missing or malformed.
- The key was revoked.
- You are using a device token (`tfd_...`) instead of an API key (`tf_live_...`).
- The key belongs to a different workspace.

### 403 Forbidden

The key does not have the required scope. Create a key with both
`messages:write` and `messages:read`, or use the correct key for the action.

### 404 Not Found

The message ID does not exist in this workspace. Check the ID and the key's
workspace.

### 409 Conflict

The requested status transition is invalid, or the message belongs to another
device. This is usually a client bug. Do not retry blindly.

### 422 Validation error

The request body failed validation. Check the field types and required values.
The response contains FastAPI validation details.

### 429 Too Many Requests

The API key exceeded its rate limit. Read the `Retry-After` header and back off.
Use the same `Idempotency-Key` when retrying a send.

### 500 Server error

Retry with backoff, then check `/api/health` and `docker compose logs api`. If it
persists, report the request time, endpoint, and response request ID.

## Dashboard issues

### Data looks stale

The dashboard polls automatically. Use **Refresh**. If the API is unreachable,
the last successful data remains visible with a live indicator that stops
updating.

### I cannot create an API key

Only workspace owners and admins can create keys. If you are a member, ask the
workspace owner.

### I cannot remove a device

Only owners and admins can remove devices. Removing a device revokes its token.

### The page layout is broken

Try a hard refresh, disable browser extensions that modify pages, and use a
current Chrome, Safari, Firefox, or Edge. Report the browser and screenshot if it
persists.

## How to get help

Include:

- Workspace email or workspace ID.
- Device name and ID.
- Message ID and timestamp.
- The exact status and failure code.
- What you expected versus what happened.
- The app's Activity log (menu → Activity) and the Android version.
- For API issues: endpoint, status code, response body with secrets redacted.

Open an issue at
[gitlab.com/twoeight/txtflow/-/issues](https://gitlab.com/twoeight/txtflow/-/issues)
with secrets redacted. For security issues, email `hello@carlodflores.me`
privately instead of opening a public issue.

## Related pages

- [Getting Started](/docs/getting-started/)
- [Android App](/docs/android-app/)
- [Messages](/docs/messages/)
- [Public API](/docs/api/)
- [FAQ](/docs/faq/)
