---
title: Device protocol
description: Build a custom gateway client against the same device API the Android app uses.
---

## Who this is for

This page is for developers who want to build their own Android or hardware
gateway client while using the TxtFlow control plane. The official Android app
uses the same protocol.

If you only want to send SMS from your code, use the [Public API](/docs/api/)
instead. The device protocol is lower-level: it manages pairing, presence,
message claims, and delivery state.

## Base URL and authentication

```text
https://sms.example.com/device/v1
```

Pairing is the only unauthenticated call. Every other call uses:

```http
Authorization: Bearer tfd_...
```

The `tfd_` token is issued once at pairing and must be stored securely. It is not
the same as a dashboard API key (`tf_live_...`) and cannot call `/v1` endpoints.

## Pairing

```http
POST /device/v1/pair
Content-Type: application/json
```

```json
{
  "code": "9TQE-6RVN",
  "name": "Warehouse Android 01",
  "platform": "android",
  "appVersion": "1.0.0",
  "deviceInfo": {
    "manufacturer": "Google",
    "model": "Pixel 8",
    "androidVersion": "16"
  }
}
```

The code is the short code created by the workspace owner in **Connect phone**.
It is single-use and expires after 10 minutes.

Response `201 Created`:

```json
{
  "deviceId": "b221dab5-c83f-4011-9ff1-b61a1ccbcb7e",
  "deviceToken": "tfd_...",
  "workspaceId": "38b12a03-1fe8-4d7e-9613-6835a3f6010d",
  "workspaceName": "Demo Workspace",
  "config": {
    "deviceId": "b221dab5-c83f-4011-9ff1-b61a1ccbcb7e",
    "workspaceId": "38b12a03-1fe8-4d7e-9613-6835a3f6010d",
    "workspaceName": "Demo Workspace",
    "deviceName": "Warehouse Android 01",
    "pollingIntervalMinutes": 15,
    "foregroundPollSeconds": 60,
    "preferredSimSubscriptionId": null,
    "configVersion": 1,
    "minPollingIntervalMinutes": 15,
    "maxPollingIntervalMinutes": 1440,
    "dashboardUrl": "https://sms.example.com",
    "serverTime": "2026-12-11T05:00:00+00:00"
  }
}
```

Treat the device token as a secret. A new pairing creates a new device and token.

## Configuration

```http
GET /device/v1/config
Authorization: Bearer tfd_...
```

Returns the same `config` object. Call it on startup and after a heartbeat if the
configuration version changed.

| Field | Meaning |
| --- | --- |
| `pollingIntervalMinutes` | Server-controlled background interval. |
| `foregroundPollSeconds` | Suggested fast poll interval while the app is open. |
| `preferredSimSubscriptionId` | SIM chosen in the dashboard, or `null`. |
| `configVersion` | Incrementing version for server-side changes. |
| `minPollingIntervalMinutes` / `maxPollingIntervalMinutes` | Allowed range. |
| `dashboardUrl` | Link back to the workspace. |
| `serverTime` | Server clock; useful for diagnosing drift. |

The server controls polling and SIM preference. A custom client should not require
the user to configure these locally.

## Heartbeat

```http
POST /device/v1/heartbeat
Authorization: Bearer tfd_...
Content-Type: application/json
```

```json
{
  "appVersion": "1.0.0",
  "serviceRunning": true,
  "isOnline": true,
  "phoneNumber": "+639171234567",
  "batteryLevel": 87,
  "networkType": "wifi",
  "permissions": {
    "sendSms": true,
    "receiveSms": true,
    "phoneState": true,
    "notifications": true,
    "batteryOptimization": false
  },
  "sims": [
    {
      "subscriptionId": 1,
      "slotIndex": 0,
      "label": "Globe · SIM 1",
      "carrierName": "Globe",
      "phoneNumber": "+639171234567"
    }
  ],
  "selectedSimSubscriptionId": 1,
  "lastPollAt": 1796936704405,
  "deviceInfo": {
    "manufacturer": "Google",
    "model": "Pixel 8"
  },
  "configVersion": 1
}
```

The response is the current `config` object. Heartbeats update presence, health,
SIMs, permissions, and the app version shown in the dashboard. Send one at least
every few minutes while the gateway is active.

`lastPollAt` is Unix milliseconds.

## Claim messages

```http
GET /device/v1/messages
Authorization: Bearer tfd_...
```

Response:

```json
[
  {
    "id": "cff7636f-7ca3-4c46-b110-c40c25da229c",
    "address": "+639171234567",
    "body": "Your order is ready.",
    "attempt": 1
  }
]
```

The server returns up to 50 messages at a time by default.

### Claim semantics

- The platform atomically claims due messages for this device.
- A message is assigned to this device and **will not be returned to another
  device**.
- The claim starts a 30-minute lease by default.
- The message status becomes `fetched`.
- If you do not report a result before the lease expires, the message becomes
  `failed/lease_expired`. It is not silently re-sent.

A custom client must be prepared for ambiguous crashes. On restart, do not
blindly resend a message that was already claimed. Report a failure or wait for
the operator to retry.

## Report status

```http
POST /device/v1/messages/{messageId}/status
Authorization: Bearer tfd_...
Content-Type: application/json
```

```json
{
  "status": "sent",
  "failureCode": null,
  "errorMessage": null
}
```

Allowed `status` values: `sent`, `delivered`, `failed`.

```json
{
  "status": "failed",
  "failureCode": "no_service",
  "errorMessage": "No service"
}
```

Failure codes:

| Code | Retryable by the server? |
| --- | --- |
| `no_service` | Yes, with backoff. |
| `radio_off` | Yes, with backoff. |
| `null_pdu` | Yes, with backoff. |
| `generic_failure` | No. |
| `send_error` | No. |
| `delivery_failed` | No. |

Rules:

- Only the device that claimed the message can report a status.
- Duplicate reports are idempotent.
- Invalid transitions return `409`.
- `delivered` sets the delivery timestamp.
- A late `sent`/`delivered` report can upgrade a `lease_expired` failure.
- Retryable failures are requeued automatically up to the attempt limit.

## Inbound SMS

```http
POST /device/v1/inbound
Authorization: Bearer tfd_...
Content-Type: application/json
```

```json
{
  "address": "+639171234567",
  "body": "Thanks! See you at 10:30.",
  "timestamp": 1796936666000,
  "externalId": "sms-001",
  "metadata": {
    "subscriptionId": 1
  }
}
```

Response `201 Created` for a new message, or `200 OK` for a duplicate:

```json
{
  "id": "...",
  "direction": "inbound",
  "status": "received",
  ...
}
```

The server deduplicates by sender, timestamp, and body, or by `externalId` when
provided. Retrying the same inbound event is safe. Use a stable external ID if
your client can.

`timestamp` is Unix milliseconds.

## Errors

Errors use the same envelope as the public API:

```json
{
  "error": {
    "code": "conflict",
    "message": "Cannot change message status from delivered to sent."
  }
}
```

| Status | Meaning |
| --- | --- |
| `400` | Invalid payload, missing header, expired code. |
| `401` | Device token missing, invalid, or revoked. |
| `404` | Message/device not found. |
| `409` | Invalid state transition or wrong device. |

A `401` means the client should stop polling and ask the user to re-pair.

## Recommended client lifecycle

1. Pair and store the device token securely.
2. Load config.
3. Send a heartbeat.
4. Start a foreground poll every 60 seconds and a background poll at the server
   interval.
5. On each poll: heartbeat, config check, status/inbound outbox drain, claim
   messages, send SMS, report results.
6. On `401`, mark the device disconnected and require re-pairing.
7. On network failure, keep status/inbound events in a durable outbox and retry.

## Related pages

- [Android App](/docs/android-app/)
- [Devices](/docs/devices/)
- [Messages](/docs/messages/)
- [Security](/docs/security/)
