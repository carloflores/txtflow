# TxtFlow Gateway

The Android gateway app. Package: `app.txtflow.gateway`. License: Apache-2.0.

The gateway is a thin runtime, not a messaging app:

- Pair once by QR or short code.
- Fetch server-controlled configuration.
- Send queued SMS; receive SMS; report sent/delivered/failed.
- Report SIM, phone number, permissions, battery, app version, and logs.
- Show status, permissions, SIM, recent diagnostics.

It does **not** contain contacts, groups, threads, schedules, or automations. It
does **not** require an API URL, custom headers, gateway token, or webhook URL.

Permissions: SMS send/receive, phone state/number for SIM selection, notifications,
and camera for QR. No default-SMS role, no inbox reading.

The legacy Flutter prototype lives in the archived repository. Its useful pieces
(telephony fork, status receiver, QR scanner, theme) will be migrated here during
WP4.
