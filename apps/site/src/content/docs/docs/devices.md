---
title: Devices
description: Gateway health, polling, SIM selection, configuration, and device lifecycle.
---

## What a device is

A device is a paired Android phone. It has:

- A **device ID** and a human-readable name.
- A **phone number** and SIM metadata reported by the Android app.
- An **app version**, platform, and permission checklist.
- A **service state** (running or paused).
- A **last seen** timestamp and a **last poll** timestamp.
- A **configuration version** and a preferred SIM.

A device token authorizes the phone to fetch configuration, claim messages, and
report inbound/status events. Removing a device revokes its tokens immediately.

## Device states

| State | Meaning |
| --- | --- |
| **Online** | The phone checked in within the presence window (about 20 minutes). |
| **Offline** | No recent heartbeat. It may be off, offline, or restricted by the OS. |
| **Service running** | The app's gateway service is enabled. |
| **Service paused** | The app will not poll; queued messages wait. |
| **Needs attention** | Offline, missing permission, or an app version behind the latest release. |

A device can be online with the service paused. In that case it can still report
status, but it will not claim new messages until the service is resumed.

## Pairing a device

1. Open **Connect phone** in the dashboard.
2. Install the Android gateway if needed.
3. Scan the QR or enter the short code.
4. Grant permissions and send a test.

The pairing code is bound to the workspace, single-use, and expires after 10
minutes. A successful pairing creates a device and a device token. The app stores
the token in secure storage.

## Editing configuration

Open **Devices → Edit configuration**.

### Name

Use a name that tells you which physical phone it is, for example "Front desk
Pixel" or "Backup Globe SIM." The name is shown in messages and device lists.

### Polling interval

The interval controls the periodic background check. Android enforces a minimum
of about 15 minutes. The app also checks every 60 seconds while it is open.

Valid range: 15 to 1440 minutes. Changing the interval increments the device's
configuration version. The app applies the new interval on its next heartbeat or
config fetch.

### Preferred SIM

The phone reports its available SIMs in each heartbeat. Choose the SIM that
should send outbound messages. If no preference is set, the app uses the first
reported SIM or the Android default.

The preferred SIM is a server-side setting. You do not need to change anything
in the app. If the selected SIM disappears, the app falls back to the default.

## Multiple devices

A workspace can have more than one gateway. Each new pair creates a device.

Outbound messages are claimed by the first eligible phone that asks for work:

- If you choose a specific gateway when composing, only that device can claim it.
- If you choose **Any available gateway**, any online device can claim it.
- Once a device claims a message, the message sticks to that device. Another
  device will not claim it, even if the first device goes offline.

This is intentional: it prevents the same SMS from being sent from two phones.
If the first device never reports a result, the message becomes a visible
`failed/lease_expired` and can be retried manually.

## Message assignment and leases

When a device asks for messages, the platform:

1. Selects due outbound messages for that workspace.
2. Locks them for that device.
3. Marks them `fetched` and starts a lease.
4. Returns the message payloads to the app.

The default lease is 30 minutes. If the app does not report a result in that
window, the message becomes `failed/lease_expired`. The platform does not
silently reassign a claimed message to another phone.

## Device health fields

| Field | Source | Notes |
| --- | --- | --- |
| `appVersion` | App package info | Used for update notices. |
| `phoneNumber` | SIM / phone | May be unknown on some carriers. |
| `batteryLevel` | Android battery API | 0–100, informational. |
| `networkType` | Connectivity API | wifi, mobile, ethernet, offline, etc. |
| `permissions` | Android permission checks | Missing SMS permission blocks sending. |
| `sims` | Subscription manager | Labels, carriers, and optional phone numbers. |
| `lastSeenAt` | Heartbeat | Presence and online calculation. |
| `lastPollAt` | Message claim | Last time the device asked for work. |

## Removing a device

Choose the trash icon on the device card, or remove it from the device's menu.

Removing a device:

- Revokes all active device tokens.
- Stops it from claiming new messages immediately.
- Leaves queued messages in the workspace for another gateway.
- Does not delete historical messages.

If a phone is lost, remove it first. Then pair the replacement with a new code.

## Troubleshooting device health

### Device is online but messages stay queued

- Check the service switch in the app. If paused, messages wait.
- Check the SMS permission in the app's permission checklist.
- Check whether the message is assigned to a different device.
- Tap **Check now** in the app.

### Device is offline

- Open the app and tap **Check now**.
- Check internet and the server URL.
- Review battery optimization and OEM background restrictions.
- If the token was revoked, re-pair the phone.

### App version is outdated

The device card shows an update notice when the latest release is newer. Download
the new APK from the [download page](/download/) and install it over the existing app. The
pairing is preserved because the package and signing key are unchanged.

### Preferred SIM does not apply

- Confirm the SIM is reported in the device's SIM chips.
- Refresh the Devices page after the next heartbeat.
- In the app, tap **Check now**.

### "One or more permissions are missing"

Open the app and review the Permissions card. Grant the missing permission, then
tap **Check now**. The dashboard updates after the next heartbeat.

If the missing permission is SMS and Android will not let you enable it, allow
restricted settings first:
[Allow restricted settings](/docs/android-app/#allow-restricted-settings).

## Related pages

- [Android App](/docs/android-app/)
- [Messages](/docs/messages/)
- [Troubleshooting](/docs/troubleshooting/)
- [Device Protocol](/docs/device-protocol/)
