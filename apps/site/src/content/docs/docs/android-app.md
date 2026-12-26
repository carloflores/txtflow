---
title: Android app
description: Install, pair, permissions, background behavior, updates, and removal.
---

## What the Android app is

TxtFlow Gateway is a small Android app that does five things:

1. Pairs this phone with your self-hosted TxtFlow workspace.
2. Fetches server-controlled configuration.
3. Sends queued SMS through the selected SIM.
4. Receives SMS and forwards them to the platform.
5. Reports device health and delivery status.

It is **not** a messaging app. It has no contact list, no conversation history,
no groups, and no message composer. Your web dashboard is the control plane.

## Requirements

- Android 8.0 (API 26) or newer.
- An active SIM card with SMS service.
- Internet access.
- Notification permission on Android 13+.
- An account on your TxtFlow instance and a pairing code.

## Install the APK

TxtFlow is distributed as a signed APK because Google Play restricts apps that
send SMS outside the default messaging role.

1. Open the [download page](/download/) on the phone, or open
   [GitLab Releases](https://gitlab.com/twoeight/txtflow/-/releases) directly.
2. Download the latest signed APK.
3. Open the downloaded file from the browser notification or the Files app.
4. If Android asks, allow the browser or Files app to install unknown apps.
5. Tap **Install**.
6. If Play Protect warns that the app is unknown, first verify the checksum and
   certificate fingerprint shown on the download page. Then follow the
   install-anyway flow.

Every release is signed with the same TxtFlow release key. The download page shows
the APK SHA-256 and the signing certificate SHA-256. You can also
[build the gateway from source](/docs/build-gateway/) and sign it yourself. Do not
install an APK from a mirror or a forwarded file.

On Android 13 and newer, Android may keep SMS permission blocked until you allow
restricted settings for the sideloaded app. This is expected; see
[Allow restricted settings](#allow-restricted-settings).

### Verify a download

On a computer with Android build tools:

```bash
shasum -a 256 TxtFlow-Gateway-1.0.0.apk
apksigner verify --print-certs TxtFlow-Gateway-1.0.0.apk
```

Compare the values with the download page or the GitLab release. If they do not
match, delete the file and download again from the repository.

### Play Protect

Android may say it has not seen the app before, or that the app is unsafe. This
is expected for a sideloaded SMS app. The important safety checks are:

- The APK came from GitLab Releases or a build you produced yourself.
- The SHA-256 matches.
- The signing certificate matches.
- The source code and release notes are available in the repository.

Do not disable Play Protect permanently. If an OEM blocks the install entirely,
check the device's "Install unknown apps" settings and try a file manager. Some
managed devices block sideloading by policy; TxtFlow cannot override that.

## First launch

The app opens on **Connect this phone**. You can scan a pairing QR or enter a
short code manually.

After pairing, the app stores:

- The server URL.
- A per-device token.
- The device ID and workspace name.
- A cached copy of the last configuration.

The token is stored in Android secure storage and never shown in the UI.

## Permissions

TxtFlow requests only what it uses.

| Permission | Why it is needed | What TxtFlow does not do |
| --- | --- | --- |
| SMS send and receive | Send queued messages, receive inbound SMS. | It does not read your existing inbox, write to the system SMS database, or need the default-SMS role. |
| Phone and SIM access | List SIM cards and read the phone number for the sender. | It does not read call logs or contacts. |
| Notifications | Show an alert for incoming SMS. | It does not use notifications for advertising. |
| Camera | Scan the pairing QR. | It does not take or upload photos. |
| Internet / network state | Sync configuration, messages, and status. | It does not use your network in the background beyond gateway syncing. |

On Android 13+, the app also asks for notification permission. On some devices,
the permission settings are in **Settings → Apps → TxtFlow Gateway →
Permissions**.

### Allow restricted settings

Android 13 and newer protect sensitive settings when an app is installed from a
browser, a file manager, or `adb` instead of an app store. On Android 15 and
newer, SMS send and receive is one of those protected settings; some phone makers
apply the same rule earlier. Because TxtFlow is sideloaded by design, Android
shows a **Restricted setting** message (Android 15+ says **App was denied
access**) and refuses to grant SMS until you allow restricted settings.

You only need to do this once per install.

1. In TxtFlow Gateway, tap **Grant** next to **SMS send and receive**. If Android
   shows a restriction message, dismiss it. Android adds the next menu option
   only after it has shown that message for the app.
2. Open **Settings → Apps → TxtFlow Gateway**. If it is not listed, tap **See all
   apps**. In the app, the menu action **Android app settings** opens the same
   page.
3. Tap the **More** (⋮) menu at the top right of the app info page.
4. Tap **Allow restricted settings** and confirm with your PIN, pattern, or
   biometric.
5. Return to TxtFlow Gateway, tap **Grant** next to **SMS send and receive**, then
   **Allow** on the Android prompt. The row changes to **Ready**.

Android may label the SMS permission group "send and view SMS messages." TxtFlow
requests only send and receive; it does not request `READ_SMS`, does not read your
existing inbox, and does not become the default messaging app.

If **Allow restricted settings** is missing:

- Repeat step 1. The option stays hidden until Android has shown the restriction
  message for this app.
- Make sure you opened TxtFlow Gateway's own App info page, not the browser or
  Files app that installed it.
- Some phone makers move the option. Search Settings for "restricted settings" or
  check the whole app info page and its menu.
- Work, school, and other managed devices can block the change. Ask the device
  administrator; TxtFlow cannot override a device policy.

:::caution
Allow restricted settings only after you have verified the APK against the
[download page](/download/) or a build you produced yourself. Allowing it does not
grant SMS by itself; it unlocks the normal Android permission prompt.
:::

Updating over the existing app keeps the approval. Uninstalling and reinstalling
requires it again.

### Background reliability

Android aggressively manages background work. For reliable delivery:

1. Open the app and tap **Open** next to **Background reliability**.
2. Allow TxtFlow to ignore battery optimization.
3. On Xiaomi, Oppo, Realme, Vivo, and similar devices, also allow autostart and
   background activity in the OEM's app settings.

TxtFlow still follows Android's limits. When the app is closed, periodic checks
are about every 15 minutes. When it is open, it checks every 60 seconds.

## Pairing, re-pairing, and unpairing

### Pair

Use the QR on another screen, or enter the code shown in the dashboard on the
same phone. Pairing creates a new device token. The code is single-use and
expires after 10 minutes.

### Re-pair

If the phone is reset or the app is reinstalled, the old token is gone. Create a
new pairing code and pair again. The old device entry can be removed from the
dashboard.

### Unpair

Open the app menu and choose **Unpair this phone**, or remove the device from the
dashboard. The token is revoked immediately; the phone stops claiming messages.
Queued messages stay on the server and can be sent by another gateway.

## Connecting from a provider app

If another app such as VetOps provides its own pairing QR, open TxtFlow Gateway
and tap **Scan pairing QR**. The provider owns the message queue and hosts the
runtime APIs; see [Provider integration](/docs/provider-integration/) for the QR
format, required endpoints, and security rules.

## The gateway screen

- **Connection card** — device name, workspace, server host, and dashboard link.
- **Gateway service** — pause or resume background work.
- **Check now** — run a heartbeat, fetch config, drain statuses, and claim
  messages immediately.
- **Permissions** — readiness of SMS, phone/SIM, notifications, and battery.
- **SIM cards** — the SIMs reported by the phone. The preferred sender SIM is
  selected from the dashboard.
- **Activity** — recent local events. The full log is under the menu.
- **Menu** — activity, dashboard, documentation, Android settings, about, unpair.

The app does not show a message history. Messages live in the platform; this
keeps the phone thin and makes the web the source of truth.

## Background behavior

| State | Behavior |
| --- | --- |
| App open, service running | Foreground timer checks about every 60 seconds. |
| App closed, service running | Workmanager periodic task, minimum about 15 minutes, network required. |
| Service paused | No polling; queued messages wait. |
| Phone offline | Queue waits; when it reconnects it can claim new work. |
| Phone killed after claim | The lease expires and the message becomes `failed/lease_expired`; it is not silently re-sent. |

There is no Firebase Cloud Messaging push yet. That is planned; until then,
background delivery can wait for the periodic window.

## SIM selection

The app reports available SIMs and the phone number to the platform. In **Devices
→ Edit configuration**, choose the preferred SIM. If no preference is set, the
app uses the first reported SIM or the Android default.

If the phone has no SIM or the SIM is not ready, the app cannot send. The
dashboard shows the device as online but messages will not go out; check the
device's SIM chips and the app's permission checklist.

## Updating the app

1. Open the [download page](/download/) or GitLab Releases and check the latest version.
2. Download the new APK over the existing app.
3. Install it. Android keeps the app data and pairing because the package and
   signing key are unchanged.
4. The device page shows the app version and an update notice when it is behind
   the latest release.

Do not uninstall first unless the install instructs you to. Uninstalling removes
the device token and requires a new pairing.

## Security and privacy

- The device token is stored in Android secure storage.
- The token is sent only to the configured server over the gateway endpoints.
- The app does not read your inbox or upload your SMS history.
- Incoming messages are forwarded only while the app is installed, paired,
  permissioned, and the service is running.
- The app does not use contacts, analytics, advertising, or third-party tracking
  SDKs.

The platform stores the messages it handles so the dashboard can show them. Your
instance operator controls that data. Read [License and project](/docs/license/)
for the open-source terms.

## Uninstall

Uninstalling the app removes its local token and logs. The device entry remains
in the dashboard until you remove it. Remove the device from **Devices** to revoke
its token and keep the workspace clean.

## Related pages

- [Getting Started](/docs/getting-started/)
- [Devices](/docs/devices/)
- [Troubleshooting](/docs/troubleshooting/)
- [Build from source](/docs/build-gateway/)
- [License and project](/docs/license/)
