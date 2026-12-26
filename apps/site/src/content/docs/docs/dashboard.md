---
title: Web dashboard
description: A tour of the overview, devices, messages, API keys, and onboarding screens.
---

## The dashboard is the control plane

The web dashboard is where you manage the platform. The Android app is a thin
gateway; it does not duplicate the dashboard's controls.

The sidebar has six destinations:

| Page | What it is for |
| --- | --- |
| **Overview** | Gateway health, message volume, delivery rate, recent traffic, setup progress. |
| **Devices** | Pair phones, inspect health, edit polling and SIM preferences, remove gateways. |
| **Messages** | Threaded conversations with contact names, replies, and delivery status. |
| **API keys** | Create, reveal once, monitor last use, and revoke workspace keys. |
| **Plugins** | Install Contacts & Groups, manage extensions, and build sandboxed plugins. |
| **Connect phone** | QR/short-code pairing and install guidance. |

The header shows the active workspace, documentation, and your account avatar. On mobile, the sidebar becomes an off-canvas menu.

## Overview

### Metric cards

- **Online gateways** — active devices divided by total devices. A device is
  active when it has checked in recently.
- **Messages today** — inbound and outbound messages created since local
  midnight for the browser.
- **In the queue** — messages with status `queued` or `fetched`.
- **Delivery rate** — successful outbound messages (`sent` or `delivered`) among
  recent outbound messages with a final state. "No recent failures" means no
  `failed` messages are in the loaded sample.

The overview uses the most recent messages loaded by the dashboard. It is a
useful operational snapshot, not a billing-grade ledger.

### Message volume

The seven-day chart groups recent inbound and outbound messages by the browser's
local date. Hover a bar to see the count for that day. The chart intentionally
shows both directions so you can spot reply patterns and outbound bursts.

### Gateway health

The health card lists up to three devices with presence and last-seen time. The
**Manage** link opens the full Devices page.

If all gateways are offline, the dashboard shows a warning and a link to the
device list. Queued messages are not lost; they wait for a gateway.

### Setup checklist

The checklist tracks:

1. Account created.
2. A phone connected.
3. A first message exists.

When all steps are complete, the card confirms the workspace is ready. The
checklist is derived from current data, not a stored onboarding state.

### Live updates and refresh

The dashboard polls automatically. The **Live** indicator shows the last
successful update. **Refresh** forces an immediate reload. All pages with live
data use the same idea; the **Refresh** button is safe to use at any time.

## Devices

See [Devices](/docs/devices/) for the full lifecycle, configuration, and failure
modes. From the overview you can:

- Open **Connect phone** to add another gateway.
- Open **Devices** to edit polling or preferred SIM.
- Remove a lost or replaced phone.

## Messages

See [Messages](/docs/messages/) for delivery semantics, threads, and retries. From
the overview you can:

- See the latest traffic.
- Open the threaded inbox.
- Jump to a new conversation.

## API keys

See [Public API](/docs/api/) for the request contract. The API keys page lets you:

- Create a key with a human-readable label.
- Copy the raw key once. It is never shown again.
- See the key prefix, scopes, creation date, and last-used time.
- Revoke a key immediately.

Only workspace owners and admins can create or revoke keys. A key is scoped to
one workspace.

## Connect phone

The onboarding page has two states:

**Not connected:** a QR code, a short code, expiry countdown, install
instructions, and a same-phone code path.

**Connected:** the active gateway, last-seen time, a test-message shortcut, and
next steps. **Add another phone** creates a new pairing code.

Pairing codes are single-use and expire after 10 minutes. If the QR expires,
create a new code; the old one cannot be reused.

## What the dashboard does not do yet

- Team invites, roles, and workspace switching.
- Contacts, groups, templates, and imports.
- Scheduled and recurring messages.
- Webhook endpoints and delivery logs.
- Billing and paid plans.
- Workspace deletion in the UI.
- Editing the workspace name in the UI (the API supports it, but the control is
  not exposed yet).

If you need a workspace change that is not exposed in the dashboard, use the API
or the database directly and back up first.

## Related pages

- [Devices](/docs/devices/)
- [Messages](/docs/messages/)
- [Public API](/docs/api/)
- [Troubleshooting](/docs/troubleshooting/)
