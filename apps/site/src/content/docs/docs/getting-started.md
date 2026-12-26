---
title: First message
description: Create the first account, pair an Android phone, and send your first SMS on a self-hosted TxtFlow instance.
---

This page assumes the control plane is running. If it is not, start with the
[Self-hosting quickstart](/docs/self-hosting/).

You need:

- A reachable TxtFlow instance with HTTPS.
- An Android phone running Android 8 or newer.
- An active SIM card that can send and receive SMS.
- A browser for the dashboard.
- About five minutes.

## 1. Create the first account

1. Open `https://your-domain.example`.
2. Choose **Create account**.
3. Enter your name, email, and a password of at least 8 characters.
4. You are signed in automatically and a personal workspace is created.

The first account bootstraps the instance. After it exists, signup is closed by
default. You can reopen it temporarily with `SIGNUP_MODE=open` and a restart.

If the verification email does not arrive, the link is in the API logs when the
console email backend is in use:

```bash
cd deploy/selfhost
docker compose logs api | grep verify
```

## 2. Install the Android gateway

1. In the dashboard, open **Connect phone**.
2. Choose **Install guide** or go directly to the [download page](/download/).
3. Download the signed APK from GitLab Releases, or [build it from source](/docs/build-gateway/).
4. When Android asks, allow your browser or Files app to install unknown apps.
5. Install the APK. If Play Protect shows a warning, verify the checksum first and
   then choose the install-anyway option.

**Expected result:** TxtFlow Gateway opens on the "Connect this phone" screen.

## 3. Pair the phone

### If the dashboard is on another screen

1. In the dashboard, open **Connect phone**.
2. A QR code and a short code appear.
3. In the app, tap **Scan pairing QR**.
4. Scan the QR code.
5. The app pairs, stores its device token, and fetches configuration.

### If the dashboard is on the same phone

1. Open the dashboard in the phone browser and open **Connect phone**.
2. The page shows a short code such as `94C2-RBDG`.
3. Open TxtFlow Gateway and tap **Enter a code manually**.
4. Enter your instance URL, for example `https://sms.example.com`, and the code.
5. Tap **Connect this phone**.

The pairing code is single-use and expires after 10 minutes. If it expires, create
a new one.

**Expected result:** the app shows the gateway screen and the dashboard shows the
phone as connected.

## 4. Grant permissions

The app needs:

- **SMS send and receive** — to send queued messages and receive inbound SMS.
- **Phone and SIM access** — to list SIMs and read the sender phone number.
- **Notifications** — to alert you to incoming messages.
- **Background reliability** — recommended; opens Android's battery optimization
  settings.

The app does **not** ask to read your existing SMS inbox, does not write to the
system SMS database, does not use contacts, and does not need to be the default
messaging app.

:::caution
On Android 13 and newer, a sideloaded app cannot get SMS access until you allow
restricted settings. If **Grant** does nothing or Android says the setting is
restricted, follow
[Allow restricted settings](/docs/android-app/#allow-restricted-settings) before
continuing.
:::

After granting SMS permission, the app registers its incoming-SMS listener. The
status row changes to **Ready**.

## 5. Send your first message

1. In the dashboard, open **Messages**.
2. Enter a phone number in international format when possible, e.g.
   `+639171234567`.
3. Choose a gateway, or leave **Any available gateway**.
4. Write the message and choose **Queue message**.
5. The message appears with the status **Queued**.
6. When the phone claims it, the status becomes **Sending**.
7. The native SMS callback reports **Sent**, then **Delivered** when the carrier
   provides a delivery report.

**Expected result:** the message is delivered to the recipient, and the dashboard
shows the status timeline.

:::tip
Keep the app open for the first test. In the foreground it checks every 60 seconds;
Android limits background checks to roughly every 15 minutes.
:::

## 6. Receive your first SMS

Send an SMS to the phone's number from another phone. When TxtFlow Gateway is
connected, the message is forwarded to your instance and appears in **Messages**
with the **Received** status.

You can also tap **Check now** in the app to force an immediate sync.

## 7. Get an API key (optional)

1. In the dashboard, open **API keys**.
2. Choose **Create API key**.
3. Give it a label and create it.
4. Copy the key immediately. It is shown only once.
5. Use it with the `Authorization: Bearer tf_live_...` header.

The first request:

```bash
curl -X POST https://sms.example.com/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: first-test-1" \
  -d '{
    "to": "+639171234567",
    "body": "Hello from my self-hosted TxtFlow instance."
  }'
```

See the [Public API](/docs/api/) for the full contract.

## First-run checklist

- [ ] First account created and email verified.
- [ ] Signed APK installed or built from source.
- [ ] Phone paired and visible under **Devices**.
- [ ] SMS, phone/SIM, and notification permissions granted, including Android
      restricted settings if the phone asked for it.
- [ ] Battery optimization reviewed.
- [ ] Test message queued and delivered.
- [ ] Inbound SMS received in the dashboard.
- [ ] API key created if needed.
- [ ] Database backup scheduled.

## If something does not work

| Symptom | Try this |
| --- | --- |
| Browser cannot load the dashboard | Check DNS, Caddy logs, and ports 80/443. |
| App cannot reach the server | Check the URL, HTTPS, and the phone's internet. |
| Pairing code rejected | The code is used or expired; create a new one. |
| Dashboard shows no device | Wait for the heartbeat, then refresh; check the app's connection card. |
| Message stays queued | No online gateway, or the service is paused in the app. |
| Message stays "Sending" | The app claimed it but did not report a result; wait for the lease, then retry. |
| Inbound SMS missing | Check SMS permission, background restrictions, and whether the gateway was connected. |

The full decision tree is in [Troubleshooting](/docs/troubleshooting/).
