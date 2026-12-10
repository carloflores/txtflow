## Before you start

You need:

- An Android phone running Android 8 or newer.
- An active SIM card that can send and receive SMS.
- Internet access on the phone.
- A desktop or mobile browser for the dashboard.
- About five minutes.

You do **not** need a second phone, a developer account, a credit card, or a
default-SMS app replacement. TxtFlow runs beside your normal messaging app.

> **Using an emulator?** The Android emulator reaches your computer at
> `http://10.0.2.2:8000` instead of `http://localhost:8000`. Use that as the
> server URL when pairing a local development instance. Local HTTP is accepted
> only by debug builds; the signed release app requires HTTPS.

## 1. Create your account

1. Open the TxtFlow website and choose **Start free**.
2. Enter your name, email, and a password of at least 8 characters.
3. Create the account. You are signed in automatically and a personal workspace
   is created for you.
4. Open the verification email and follow the link. You can resend it from the
   dashboard banner if it does not arrive.

**Expected result:** the dashboard opens on **Overview**, and the sidebar shows
your workspace.

## 2. Install the Android gateway

1. In the dashboard, open **Connect phone**.
2. Choose **Install guide** or go directly to the download page.
3. Download the signed APK on the Android phone.
4. When Android asks, allow your browser or Files app to install unknown apps.
5. Install the APK. If Play Protect shows a warning, verify the checksum first
   and then choose the install-anyway option.

The download page publishes the APK SHA-256 and signing-certificate fingerprint.
Read [Android App](/docs/android-app) for OEM-specific and Play Protect details.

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
4. Enter the server URL and the code.
5. Tap **Connect this phone**.

The pairing code is single-use and expires after 10 minutes. If it expires,
create a new one.

**Expected result:** the app shows the gateway screen and the dashboard shows
the phone as connected.

## 4. Grant permissions

The app needs:

- **SMS send and receive** — to send queued messages and receive inbound SMS.
- **Phone and SIM access** — to list SIMs and read the sender phone number.
- **Notifications** — to alert you to incoming messages.
- **Background reliability** — recommended; opens Android's battery
  optimization settings.

The app does **not** ask to read your existing SMS inbox, does not write to the
system SMS database, does not use contacts, and does not need to be the default
messaging app.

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

> **Keep the app open for the first test.** When the app is in the foreground it
> checks every 60 seconds. Android limits background checks to roughly every
> 15 minutes, so the first test is faster with the app open.

## 6. Receive your first SMS

Send an SMS to the phone's number from another phone. When TxtFlow Gateway is
connected, the message is forwarded to the platform and appears in **Messages**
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
curl -X POST https://your-txtflow.example/v1/messages \
  -H "Authorization: Bearer tf_live_..." \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: first-test-1" \
  -d '{
    "to": "+639171234567",
    "body": "Hello from the TxtFlow API."
  }'
```

See the [Public API](/docs/api) for the full contract.

## First-run checklist

- [ ] Account created and email verified.
- [ ] Signed APK installed.
- [ ] Phone paired and visible under **Devices**.
- [ ] SMS, phone/SIM, and notification permissions granted.
- [ ] Battery optimization reviewed.
- [ ] Test message queued and delivered.
- [ ] Inbound SMS received in the dashboard.
- [ ] API key created if needed.

## If something does not work

| Symptom | Try this |
| --- | --- |
| App cannot reach the server | Check the URL, HTTPS/HTTP, and the phone's internet. |
| Pairing code rejected | The code is used or expired; create a new one. |
| Dashboard shows no device | Wait for the heartbeat, then refresh; check the app's connection card. |
| Message stays queued | No online gateway, or the service is paused in the app. |
| Message stays "Sending" | The app claimed it but did not report a result; wait for the lease, then retry. |
| Inbound SMS missing | Check SMS permission, background restrictions, and whether the gateway was connected. |

The full decision tree is in [Troubleshooting](/docs/troubleshooting).
