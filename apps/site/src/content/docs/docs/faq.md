---
title: FAQ
description: Direct answers to the questions people ask before self-hosting TxtFlow.
---

## The basics

### What is TxtFlow?

TxtFlow is a web platform plus an Android app that turns a phone and its SIM into
an SMS gateway. You send messages from the web dashboard or the API; the phone
sends them through its own SIM.

### Is TxtFlow free?

The software is free and open source under AGPL-3.0 and Apache-2.0. Your carrier
still charges for SMS according to your mobile plan, and you pay for the server you
run it on. There is no per-message fee from TxtFlow.

### Do I need a second phone?

No. You can use your main Android phone. TxtFlow runs beside your normal
messaging app.

### Does TxtFlow replace my messaging app?

No. It does not need to be the default SMS app, does not read your existing SMS
inbox, and does not write messages into your normal conversation list.

### Does it read all my texts?

No. It only handles SMS received while the gateway app is installed, paired,
permissioned, and connected. It does not import old messages.

### Does it use my phone number?

Yes. Outbound SMS are sent from the SIM selected in the dashboard. The recipient
sees your number, not a TxtFlow number.

### Which countries and carriers work?

Any carrier that supports SMS on an Android phone should work. Application
traffic, volume, and A2P rules vary by carrier and country. Test before relying
on it for critical messages.

## Installation and pairing

### Why is the app not on Google Play?

Google Play restricts apps that send SMS outside the default messaging role.
TxtFlow is distributed as a signed APK so the gateway can stay thin and separate
from your normal messages app. GitLab Releases publishes checksums and a signing
fingerprint, and you can build it from source.

### Is sideloading safe?

Install only from GitLab Releases or a build you produced yourself. Verify the
SHA-256 and signing certificate, and keep Play Protect enabled. The source code
and release notes are part of the project.

### Why is the SMS permission greyed out?

Android 13 and newer restrict sensitive settings for apps installed outside an app
store; from Android 15, SMS is included. Open **Settings → Apps → TxtFlow
Gateway → ⋮ → Allow restricted settings**, confirm with your screen lock, then
grant SMS in the app. You may need to tap **Grant** in the app once first so
Android registers the request and unlocks the menu option. See
[Allow restricted settings](/docs/android-app/#allow-restricted-settings) if the
option is missing.

### How do I pair a phone?

Open **Connect phone** in the dashboard. Scan the QR with the app, or enter the
short code on the same phone. The code expires after 10 minutes.

### Why did my pairing code stop working?

Codes are single-use and expire after 10 minutes. Create a new one.

### Can I pair more than one phone?

Yes. Each pairing creates a device. A message is claimed by one device; it will
not be sent by two phones.

### What happens if I uninstall the app?

The local device token and logs are removed. The device entry remains on the
server until you remove it. Removing the device revokes its token. Reinstall and
pair again to use it.

## Sending and delivery

### How long does a message take?

When the app is open, it checks about every 60 seconds, so delivery often starts
within a minute. When the app is closed, Android limits background checks to
about 15 minutes. The carrier then adds its own delivery time.

### Why is my message stuck in the queue?

No phone is claiming work. Check that a device is online, the service is running,
and SMS permission is granted. Tapping **Check now** in the app forces a sync.

### What does "Sending" mean?

The phone claimed the message but has not reported a result yet. If it does not
report before the lease expires, the message becomes a visible failure.

### Why did a message fail after it was claimed?

The phone may have been killed, lost service, or failed to report. TxtFlow does
not silently re-send it because that could create a duplicate. Retry explicitly
after checking the phone.

### Does TxtFlow guarantee delivery?

No. TxtFlow hands the SMS to Android and records the carrier's report. Delivery
depends on the recipient, carrier, and network. `sent` is not proof of receipt.

### Why do some messages never show Delivered?

Not every carrier provides delivery reports. If the recipient receives the
message but the status stays `sent`, the report is missing, not the SMS.

### Can I send long messages?

Yes. Android splits them into multipart SMS. Your carrier bills each segment.

### Can I send to multiple people at once?

Not yet. Bulk sending and groups are planned.

### Can I schedule messages?

Not yet. Scheduling is planned.

### Can I send marketing messages?

Only with proper consent and opt-outs, and only if your carrier permits it.
Unsolicited bulk marketing can get a SIM blocked. Read [License and project](/docs/license/)
and your carrier's rules.

## Inbound SMS

### Why are incoming messages not showing?

Check SMS permission, the gateway service, the pairing, and the app's connection.
TxtFlow only forwards messages received while connected. It does not read your
existing inbox.

### Can I reply to an inbound message?

Yes, reply from the web by composing a new message to the sender. Threaded
conversations and quick replies are planned.

### Do incoming messages cost anything?

Receiving SMS is usually included in your mobile plan. Check your carrier.

## API

### How do I get an API key?

Create one in **API keys**. Copy it immediately; it is shown once.

### What is the API base URL?

The public URL of your own instance, for example `https://sms.example.com`. The send
endpoint is `POST /v1/messages`.

### How do I avoid duplicate messages on retry?

Use a stable `Idempotency-Key` for each logical send. A replay returns the
existing message instead of creating a new one.

### Is there a message list endpoint?

Not yet. You can read one message by ID. A paginated list is planned.

### Are there webhooks?

Not yet. Server-side webhook delivery with retries and signatures is planned.

### What are the rate limits?

60 requests per minute per API key by default, configurable on the server.
Carrier and Android SMS limits also apply.

### Can I use the API from a browser?

Do not put an API key in browser code. Call the API from a server-side backend.

## Account and data

### Can I rename my workspace?

The API supports renaming, but the dashboard control is not exposed yet. Use the
API or update the database directly, and back up first.

### Can I invite team members?

Not yet. Workspaces are currently personal. Team invites and roles are planned.

### Can I delete my account or messages?

Self-service deletion is not available yet. The operator of your instance controls
the database. Use SQL or restore a backup after reviewing the change. There is no central copy to contact.

### Who can see my messages?

Only users with access to your workspace and the operator of your instance. Because
you self-host, that operator is you or your organization. TxtFlow does not receive
your data.

### Is my data encrypted?

Traffic should use HTTPS. Secrets such as session tokens, device tokens, and API
keys are hashed at rest. Database and infrastructure encryption depend on your
deployment. Use encrypted disks, encrypted backups, and a least-privilege database
user.

## Support

### Where do I get help?

Start with [Troubleshooting](/docs/troubleshooting/). Then open an issue at
[gitlab.com/twoeight/txtflow/-/issues](https://gitlab.com/twoeight/txtflow/-/issues)
with the workspace, device, message ID, and status.

### How do I report a security issue?

Email `hello@carlodflores.me` privately. Do not open a public issue. See the
repository's security policy for scope and disclosure guidance.
