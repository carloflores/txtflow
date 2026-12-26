---
title: Plugins
description: Install Contacts & Groups, build a sandboxed plugin in the dashboard, and share bundles.
---

TxtFlow extensions live in **Plugins** in the dashboard. The first official
plugin is **Contacts & Groups**, a workspace address book with CSV import/export,
groups, and SMS to one person or a whole group.

Plugins are installed once per instance. Their data is scoped to the active
workspace, so separate workspaces keep separate contacts.

## Install Contacts & Groups

1. Sign in as a workspace owner or admin.
2. Open **Plugins → Store**.
3. Read the permissions on the Contacts & Groups card.
4. Select **Install**.

The plugin adds **Contacts** and **Groups** to the sidebar. When a newer official
version is bundled, the store shows **Update**; updating keeps the address book
and groups. It requests two host permissions:

| Permission | What it allows |
| --- | --- |
| `messages:send` | Queue SMS through a paired Android gateway. |
| `devices:read` | List gateway names, numbers, and online state. |

Only owners and admins can install, edit, enable, export, or uninstall a plugin.
Any workspace member can use an installed plugin.

## Contacts & Groups

- Add contacts with name, phone number, email, company, and notes.
- Import a CSV with `name`, `phone`, `email`, `company`, and `notes` columns.
  Missing headers fall back to the first two columns.
- Export the address book as CSV.
- Create groups, add or remove members, and message the whole group.
- Select several contacts and add them to a group or message them at once.
- Duplicate phone numbers are rejected per workspace.

Messages queue on the normal TxtFlow delivery pipeline. If no gateway is online,
they stay queued until a phone checks in.

## Build your own

Open **Plugins → Create plugin**. The studio starts from a working notes plugin:

```text
plugin.json      the manifest: navigation, collections, permissions
ui/index.html    the sandboxed screen
ui/app.js        reads and writes the notes collection through window.TxtFlow
ui/styles.css    themed CSS
README.md        a starter guide
```

Edit the files, select **Save**, enable the plugin, then select **Preview**.
Export the bundle to share it; import a bundle on another instance from
**Plugins → Import bundle**.

### How it runs

```text
Dashboard (Vue)
  └── sandboxed iframe  — no cookies, no parent DOM, no arbitrary network
        │  window.TxtFlow postMessage SDK
        ▼
      TxtFlow API
        ├── manifest-validated record storage (per workspace)
        └── permission-gated messaging and gateway actions
```

The iframe uses `sandbox="allow-scripts allow-forms"` and an opaque origin. Its only bridge is
a small SDK served by the instance. The dashboard validates RPC methods, and the
API re-checks the plugin manifest and workspace on every request.

### Manifest

```json
{
  "schemaVersion": 1,
  "id": "notes",
  "name": "Notes",
  "version": "1.0.0",
  "description": "A tiny notebook.",
  "author": "You",
  "icon": "notes",
  "permissions": [],
  "collections": [
    {
      "name": "notes",
      "label": "Notes",
      "fields": [
        { "key": "title", "label": "Title", "type": "text", "required": true, "searchable": true },
        { "key": "body", "label": "Body", "type": "longtext" }
      ]
    }
  ],
  "navigation": [{ "label": "Notes", "icon": "notes", "page": "notes" }],
  "ui": { "entry": "ui/index.html" }
}
```

Field types are `text`, `longtext`, `phone`, `email`, `url`, `number`,
`boolean`, `date`, and `select`. Fields can be `required`, `searchable`, and
(for text, phone, and email) `unique`.

A plugin can also declare a `contactDirectory` with a collection, name field, and
phone field. The first enabled provider supplies contact names to the core
Messages threads and the new-message autocomplete. Contacts & Groups uses this.
It is read-only for the active workspace and does not give the plugin message
access.

### SDK

```js
const init = await TxtFlow.ready

await TxtFlow.records.list('notes', { q: 'ideas', limit: 50 })
await TxtFlow.records.create('notes', { title: 'Hello', body: 'World' })
await TxtFlow.records.update('notes', id, { title: 'Edited' })
await TxtFlow.records.remove('notes', id)
await TxtFlow.records.createMany('notes', [{ title: 'One' }, { title: 'Two' }])

await TxtFlow.messages.send({ to: '+639171234567', body: 'Hello' })
await TxtFlow.devices.list()

await TxtFlow.ui.navigate('notes')
await TxtFlow.ui.openMessages({ to: '+639171234567' })
await TxtFlow.ui.download({ filename: 'notes.json', content: json })
```

All methods return promises. `messages.send` requires `messages:send`;
`devices.list` requires `devices:read`. `ui.openMessages` requires `messages:send`
and opens the core conversation for a number. The host sends theme tokens as
`--tf-*` CSS variables, which the starter CSS uses.

### Limits

- 40 files per bundle.
- 256 KB per text file.
- 1 MB per bundle.
- 10,000 records per workspace, per plugin.
- 200 records per list request; 500 per bulk create or delete.
- No binary uploads, arbitrary outbound HTTP, scheduled jobs, or webhooks yet.
- Uninstalling deletes the plugin's records for every workspace.

## Sharing and safety

Treat installing a plugin as trusting its code with the permissions it declares.
The sandbox blocks cookie and DOM access and direct `fetch`/XHR/WebSocket requests,
but a plugin can still use `messages:send` to queue SMS if you approve it.

Share a plugin by selecting the export button on its card. The JSON bundle
contains the manifest and every file. There is no hosted public registry yet;
self-hosted operators can distribute bundles directly.

Plugin records are stored in Postgres and are included in normal database
backups. Export the bundle before uninstalling if you want to keep the code.
