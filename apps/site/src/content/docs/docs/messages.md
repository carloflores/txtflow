---
title: Messages
description: Compose, queue, delivery states, retries, inbound SMS, and best practices.
---

## How sending works

TxtFlow does not operate a carrier link. The SMS leaves the Android phone's own
SIM using Android's `SmsManager`. The platform queues the message, a paired phone
claims it, the phone sends it, and the native SMS callbacks report the result.

```text
Queue (server) → Claim (phone) → Send (SmsManager) → Sent/Delivered (phone) → Dashboard
```

## Conversations

Open **Messages** in the dashboard. The left panel lists conversation threads;
the right panel shows the selected thread and composer.

1. Pick an existing conversation or choose **New**.
2. For a new conversation, type a phone number or a contact name. Contacts from
   **Contacts & Groups** appear as suggestions.
3. Choose a gateway, or leave **Any available gateway**.
4. Write the body. The composer shows the character count and the number of SMS
   segments. A standard GSM message is 160 characters; multipart messages are
   split by Android and may be billed as multiple SMS.
5. Choose **Send**.

The message is accepted even if no phone is online. It waits in the queue.

Each thread groups inbound and outbound messages by phone number. When the
Contacts & Groups plugin is installed, thread titles and avatars use the matching
contact name, and the contact's message action opens the core conversation.

## Contact directory

**Contacts & Groups** declares a `contactDirectory` capability. Core Messages
reads only that directory for the active workspace to:

- Label threads by contact name.
- Suggest contacts in the new-message composer.
- Open the right thread from a contact's message action.

Matching is tolerant of country-code formatting: `09171234567` matches
`+639171234567` by comparing the last ten digits. Without a contact-directory
plugin, threads still work and display phone numbers.

## Statuses

| Status | Meaning |
| --- | --- |
| `queued` | Accepted by the platform; waiting for a gateway. |
| `fetched` | A phone claimed it and is expected to send it. Shown as **Sending** in the dashboard. |
| `sent` | Android handed the message to the radio. The carrier may still fail to deliver it. |
| `delivered` | The carrier sent a delivery report confirming receipt. Not every carrier provides this. |
| `failed` | The message did not send, the delivery report failed, or the lease expired. Check `failureCode`. |
| `received` | Inbound SMS received by the gateway and stored in the platform. |

A message moves forward, not backward. Duplicate reports are idempotent. A late
report can upgrade an unconfirmed lease failure to `sent` or `delivered`.

## What "at-most-once" means

TxtFlow deliberately chooses **at-most-once dispatch**:

- A message is claimed by one device and carries a 30-minute lease.
- Once claimed, another device will not claim it.
- If the phone does not report a result before the lease expires, the message
  becomes `failed` with `failureCode: lease_expired`.
- The platform does not silently re-send it.
- Manual retry creates a **new message** with a link to the original.

This prevents duplicate OTPs, duplicate reminders, and double charges. The
trade-off is that an ambiguous crash can produce a visible failure even if the
SMS actually left the phone. Check the phone before retrying an unconfirmed
message.

## Failure codes and retries

| Code | Meaning | Automatic retry? |
| --- | --- | --- |
| `no_service` | No cellular service reported by Android. | Yes, with backoff, up to the attempt limit. |
| `radio_off` | Radio/airplane mode off. | Yes, with backoff. |
| `null_pdu` | Android rejected the PDU. | Yes, with backoff. |
| `generic_failure` | Android reported a generic send failure. | No; manual retry. |
| `send_error` | The app could not hand the message to Android. | No; manual retry. |
| `delivery_failed` | The carrier did not confirm delivery. | No; manual retry. |
| `lease_expired` | The phone claimed it but did not report a result in time. | No; manual retry. |

A confirmed transient failure is requeued with an increasing delay. The attempt
counter is visible in the message. After the maximum attempts, the message ends
as `failed`.

### Why retry creates a new message

Resetting the old row would make late status reports ambiguous: a late report
from the first phone could incorrectly mark the retried message. A new row keeps
the original history intact and gives the retry its own delivery state.

## Inbound SMS

When the gateway receives an SMS, it posts the sender, body, and timestamp to the
platform. The dashboard shows it as **Received**. Duplicate posts are ignored by
the inbound key, so retries are safe.

TxtFlow does not read the phone's existing SMS history, does not write to the
system SMS database, and does not require the app to be the default messaging
app. Messages received while the app is not installed, is not paired, or lacks
SMS permission will not appear. If Android has blocked SMS permission for the
sideloaded app, allow restricted settings first:
[Allow restricted settings](/docs/android-app/#allow-restricted-settings).

Inbound delivery is best-effort while the phone is online. If the app is offline,
the message is kept in the phone's local outbox and retried on the next sync.

## Search and conversation history

The conversation list supports:

- Search by contact name, phone number, or latest message body.
- A waiting-for-reply dot on threads whose latest inbound message has no reply.
- Latest-message preview, relative time, and contact name.
- The full thread history for the selected number, with day separators.
- Status chips, failure reasons, attempt count, gateway label, and **Retry** on a
  failed outbound message.

The dashboard loads the 100 most recent threads and the latest 200 messages in the
selected thread. A paginated archive is planned.

## Delivery reports

`sent` means Android handed the SMS to the radio. It does not guarantee the
recipient received it. `delivered` depends on the carrier and the network
returning a delivery report.

If a carrier never returns delivery reports, messages may stay `sent`. This is
normal and is not a TxtFlow failure. If you need guaranteed delivery evidence,
use a recipient number and carrier that support reports, and test before relying
on it for critical workflows.

## Message length and billing

- Standard GSM characters: up to 160 characters per segment.
- Multipart messages are split automatically by Android.
- Non-GSM characters can reduce the segment size.
- Your carrier bills each segment according to your plan.

TxtFlow stores the body and sends it as written; it does not change the content.

## Volume and carrier limits

Android and carriers apply their own limits. Personal SIMs are not intended for
high-volume A2P traffic. Sending too quickly can trigger carrier throttling, SMS
failures, or SIM suspension.

For low-volume transactional messages:

- Respect consent and opt-outs.
- Avoid unsolicited marketing.
- Keep messages short and identifiable.
- Test with your carrier before a launch.
- Read [License and project](/docs/license/) and the [FAQ](/docs/faq/).

The API has a configurable per-key rate limit. Carrier and Android SMS limits still
apply.

## Common questions

### Can I send from the app?

The app is a gateway. Compose from the web dashboard or the public API. The app
shows status, permissions, SIMs, and logs, not a message history.

### Can I schedule a message?

Scheduling is not available yet.

### Can I send to multiple recipients?

Bulk sending and groups are not available yet. Send one message at a time from
the dashboard or API.

### Can I delete a message?

Message deletion is not exposed in the dashboard yet. The instance operator can
delete rows directly or restore a backup; take a backup first.

### Why is my message "Sending" for a long time?

The phone claimed it but did not report a result. Wait for the lease to expire,
then retry. Check that the phone is powered on and has service.

## Related pages

- [Devices](/docs/devices/)
- [Public API](/docs/api/)
- [Troubleshooting](/docs/troubleshooting/)
- [License and project](/docs/license/)
