# TxtFlow Gateway

The Android app that turns a phone into the TxtFlow SMS gateway.

- Package: `app.txtflow.gateway`
- One build for every account and self-hosted instance
- Pair once by QR or short code with a TxtFlow platform, or scan a provider-hosted
  QR (`txtflow://connect/v1`) to connect directly to an app such as VetOps
- Platform configuration is server-driven; provider connections receive their
  manifest from the provider's one-time pairing exchange
- No local contacts, threads, groups, schedules, or message history
- License: Apache-2.0

## What it does

1. Pairs with a short-lived code and stores a device token in Android secure
   storage.
2. Fetches its configuration: polling interval, preferred SIM, dashboard URL, and
   config version.
3. Sends heartbeats with app version, phone number, SIMs, battery, network,
   permissions, and last poll time.
4. Claims queued outbound messages, sends them through the selected SIM, and
   reports sent/delivered/failed.
5. Receives SMS, forwards them to the platform, and shows a local notification.
6. Keeps a local status outbox so reports survive app restarts and network loss.

## Permissions

- `SEND_SMS`, `RECEIVE_SMS`
- `READ_PHONE_STATE`, `READ_PHONE_NUMBERS` for SIMs and the sender number
- `POST_NOTIFICATIONS`
- `CAMERA` for QR pairing
- `INTERNET`, `ACCESS_NETWORK_STATE`
- `RECEIVE_BOOT_COMPLETED`, `WAKE_LOCK`
- Battery optimization exemption is optional but recommended

The app does **not** request `READ_SMS`, `WRITE_SMS`, MMS permissions, contacts,
or the default-SMS role. It runs beside the user's normal messaging app.

## How delivery works

- The server claims outbound messages with a lease.
- The app sends through `SmsManager` with a selected SIM subscription.
- The native sent/delivered receiver writes status events to
  `FlutterSharedPreferences` (`status_outbox`).
- The Dart gateway drains that outbox and reports each status to
  `/device/v1/messages/{id}/status`.
- Inbound SMS goes to `/device/v1/inbound`; failures are queued locally and
  retried.
- Status reports and inbound posts are idempotent. The server deduplicates.

The app is at-most-once on the server side: it never re-sends a message that was
already claimed. A lease expiry becomes a visible failure.

## Provider-hosted connections

TxtFlow Gateway can also act as the phone gateway for an external provider app.
The provider creates a short-lived one-time code and displays a QR using:

```text
txtflow://connect/v1?server=https%3A%2F%2Fapi.vetops.example&code=<code>
```

TxtFlow Gateway exchanges the code at `POST {server}/txtflow/v1/pair` and stores
the returned gateway URL, auth headers, optional webhook, polling preference,
whitelist, and capabilities in Android secure storage. Runtime calls then use the
provider endpoints (`/messages`, `/inbound`, `/message/status`, and optional
`/health-check` and `/heartbeat`).

The public contract is at
<https://txtflow.carlodflores.me/docs/provider-integration/>. A runnable
reference provider is in [`examples/provider_minimal`](examples/provider_minimal/README.md).

## Background behavior

- Foreground: checks every 60 seconds while the app is open.
- Background: Workmanager periodic task, minimum 15 minutes, network required.
- A persistent foreground service and FCM wake-ups are future work.
- Battery optimization exemptions and OEM background policies still matter.

## Local development

```bash
cd apps/gateway
flutter pub get
flutter analyze
flutter test
flutter run -d emulator-5554
```

Build a debug APK:

```bash
flutter build apk --debug
```

### Pairing against a local API

Debug builds accept local HTTP; release builds require HTTPS. The API is on the
host at `http://127.0.0.1:8000`. From the Android emulator the host is
`http://10.0.2.2:8000`:

1. Start Postgres and the API.
2. Run the app.
3. Tap **Enter a code manually**.
4. Server URL: `http://10.0.2.2:8000`
5. Pairing code: create one from the dashboard's **Connect phone** page.
6. Tap **Connect this phone**.

The API's `TRUSTED_HOSTS` must include `10.0.2.2` for emulator testing. The
development `.env.example` includes it.

## Release signing

The local development release key is at:

- `android/app/txtflow-release.jks`
- `android/key.properties`

Both are git-ignored. **Back them up in a password manager and offline before
sharing an APK.** Losing the key prevents updates to existing installs.

Build a signed release with the repository script:

```bash
../../scripts/release_apk.sh
```

The script verifies the signature, computes the APK SHA-256 and certificate
fingerprint, and writes `apps/site/src/data/android-release.json`. Upload the APK to
GitLab Releases afterward. See `docs/release.md` for the full process.

## Attribution

The app uses a modified copy of the `telephony` Flutter plugin in
`packages/s_telephony` (MIT). TxtFlow's changes are SIM-aware sending,
sent/delivered status callbacks, and removal of system SMS provider writes. See
the plugin's `LICENSE` and `README.md`.

## Known limitations

- No FCM, so background delivery can wait for the Workmanager window.
- No local message history or contacts by design.
- Android carrier SMS rate limits apply.
- Play Protect may warn when installing a sideloaded SMS app.
- Signed APKs, checksums, and the release manifest are published through GitLab Releases and `scripts/release_apk.sh`.
