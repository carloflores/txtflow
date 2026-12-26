# Plugins

TxtFlow has an extension system with an in-dashboard store and a plugin studio.
Plugins add screens, storage, and permission-gated capabilities without changing
the core dashboard.

The first official plugin is **Contacts & Groups**: a workspace address book with
CSV import/export, group membership, and SMS to one contact or a whole group. Its
declared `contactDirectory` also supplies contact names to the core conversation
threads, and its message action opens the matching Messages thread.

## Install a plugin

1. Sign in as a workspace **owner** or **admin**.
2. Open **Plugins** in the sidebar.
3. Open the **Store** tab.
4. Review the requested permissions and select **Install**.

Installed plugins add their navigation entries to the sidebar immediately. A
workspace member can use a plugin; only owners and admins can install, edit,
enable, export, or uninstall one. When an official plugin has a newer bundled
version, the store card shows **Update**; updating replaces its manifest and files
but keeps every workspace's records.

To install Contacts & Groups, choose **Install** on its store card. Its records
are scoped to the active workspace, so two workspaces do not share contacts.

## How plugins run

Plugins are **instance-wide installations** with **workspace-scoped data**.

```text
Vue dashboard
  └── sandboxed iframe (opaque origin, scripts + forms)
        │  postMessage SDK: records, messages, devices, downloads
        ▼
      FastAPI plugin API
        ├── plugin manifests and files in Postgres
        ├── plugin_records: workspace + plugin + collection
        └── allow-listed actions (send SMS, list gateways)
```

- Every plugin UI is served from `/api/plugins/<id>/assets/...` with a sandbox
  CSP and is embedded with `sandbox="allow-scripts allow-forms"`. It has no
  `allow-same-origin`, so it cannot read dashboard cookies, local storage, or the
  parent DOM. Forms are allowed so the UI can use normal submit handlers, but
  the CSP `form-action 'none'` and the SDK keep submissions inside the plugin.
- The only bridge is `window.TxtFlow`, a postMessage RPC client served from
  `/api/plugins/runtime/sdk.js`. The dashboard validates the frame source, the
  plugin collection names, and the RPC method allow-list.
- Messaging and gateway access require explicit manifest permissions. The API
  checks them again server-side.
- Plugin records use a generic schema-driven store. The server validates every
  field, rejects unknown keys, and enforces required, `unique`, and `maxLength`
  rules from the manifest.
- Uninstalling a plugin deletes its files and every workspace's records for it.
  Export the bundle first if you want to keep the code.

## Build a plugin in the studio

1. Open **Plugins → Create plugin**.
2. Enter a lowercase id, name, and description.
3. The starter bundle includes a valid manifest, a sandboxed HTML page, an
   `app.js` example that reads and writes a `notes` collection, and themed CSS.
4. Edit `plugin.json`, `ui/index.html`, `ui/app.js`, and any other text files in
   the editor. **Save** validates the manifest and files on the server.
5. Enable the plugin in the file rail, then select **Preview**.
6. Export the bundle to share it, or import it on another instance.

The studio supports files up to 256 KB each and bundles up to 1 MB. Plugins are
text-only; embed small images as data URLs inside CSS or HTML.

## Bundle format

An exported bundle is a single JSON file:

```json
{
  "manifest": {
    "schemaVersion": 1,
    "id": "contacts",
    "name": "Contacts & Groups",
    "version": "1.0.0",
    "description": "A workspace address book with groups.",
    "author": "TxtFlow",
    "icon": "users",
    "homepage": "https://txtflow.carlodflores.me",
    "permissions": ["messages:send", "devices:read"],
    "collections": [],
    "contactDirectory": {
      "collection": "contacts",
      "nameField": "name",
      "phoneField": "phoneNumber"
    },
    "navigation": [{ "label": "Contacts", "icon": "users", "page": "contacts" }],
    "ui": { "entry": "ui/index.html" }
  },
  "files": {
    "ui/index.html": "<!doctype html>..."
  }
}
```

Install a shared bundle from **Plugins → Import bundle**. The import is rejected
if the id is already installed or the bundle fails validation.

## Manifest reference

| Field | Rules |
| --- | --- |
| `schemaVersion` | Must be `1`. |
| `id` | `^[a-z][a-z0-9-]{1,40}$`, unique, reserved words are rejected. Cannot change after install. |
| `name` | 1–80 characters. |
| `version` | Semver-like, for example `1.0.0` or `1.2.0-beta.1`. |
| `description` | Up to 600 characters, shown in the store. |
| `author` | Up to 80 characters. |
| `icon` | Icon name from the dashboard set (`users`, `folder`, `notes`, `sparkles`, `settings`, `tag`, …). Unknown names fall back to a puzzle. |
| `homepage` | Optional `http(s)` URL. |
| `permissions` | Subset of `messages:send`, `devices:read`. |
| `collections` | Up to 20 record collections. |
| `contactDirectory` | Optional. Declares the collection and fields that provide contact names to the Messages screen. |
| `navigation` | 1–8 sidebar entries. Each has `label`, optional `icon`, and optional `page`. |
| `ui.entry` | Relative path to an `.html` file included in `files`. |

### Contact directory capability

A plugin can supply the contact names used by the core Messages screen. The
official Contacts & Groups plugin declares:

```json
"contactDirectory": {
  "collection": "contacts",
  "nameField": "name",
  "phoneField": "phoneNumber"
}
```

The first enabled installed plugin with a valid `contactDirectory` provides the
workspace's contact directory. The API reads only the declared collection for the
current workspace. Conversation threads match numbers with a country-code-tolerant
key (the last ten digits), so `09171234567` matches `+639171234567`. The directory
also powers the composer's contact autocomplete and the "Open conversation"
action in Contacts & Groups.

This is a read-only core capability. It does not give the providing plugin access
to messages, and it does not let other plugins read the contact collection. If no
directory plugin is installed, conversations still work by phone number.

### Collections and fields

```json
{
  "name": "contacts",
  "label": "Contacts",
  "fields": [
    {
      "key": "phoneNumber",
      "label": "Phone number",
      "type": "phone",
      "required": true,
      "searchable": true,
      "unique": true
    }
  ]
}
```

Field types:

| Type | Validation |
| --- | --- |
| `text` | Trimmed string, default max 500; set `maxLength` up to 10,000. |
| `longtext` | Same as text, default max 10,000. |
| `phone` | Digits plus `+ ( ) . -` and spaces; 7–15 digits. |
| `email` | Basic email shape, up to 254 characters. |
| `url` | `http` or `https` URL. |
| `number` | Finite JSON number. |
| `boolean` | JSON `true` or `false`. |
| `date` | ISO date `YYYY-MM-DD`; an ISO datetime is accepted and stored as a date. |
| `select` | One of the declared `options`. |

`required`, `searchable`, and `unique` are optional booleans. Only text, phone,
and email fields can be unique. Uniqueness is enforced per workspace, plugin, and
collection. `searchable` fields feed the `q` search. If no field is marked
searchable, all text-like fields are searched.

## SDK reference

Load the SDK before your app script:

```html
<script src="/api/plugins/runtime/sdk.js"></script>
```

All methods return promises. The host applies theme tokens as CSS variables:
`--tf-bg`, `--tf-surface`, `--tf-ink`, `--tf-accent`, `--tf-radius`,
`--tf-font`, and friends.

### Lifecycle

```js
const init = await TxtFlow.ready
// init.plugin, init.workspace, init.user, init.theme, init.page

TxtFlow.on('navigate', (page) => {
  // The dashboard sidebar changed the active plugin page.
})

TxtFlow.init() // the payload again
```

### Records

```js
await TxtFlow.records.list('contacts', {
  q: 'ada',
  filter: { groupId: groupId },
  sort: '-createdAt',
  limit: 50,
  offset: 0,
})
// { items, total, limit, offset }

await TxtFlow.records.get('contacts', id)
await TxtFlow.records.create('contacts', { name: 'Ada', phoneNumber: '+63917...' })
await TxtFlow.records.update('contacts', id, { company: 'Engines Ltd.' })
await TxtFlow.records.remove('contacts', id)
await TxtFlow.records.createMany('contacts', [{ name: 'Grace', phoneNumber: '+63917...' }])
await TxtFlow.records.removeMany('contacts', [id1, id2])
```

Updates are partial merges. Sending `null` or an empty string clears an optional
field. Maximums: 200 items per list request, 500 items per bulk create or delete,
10,000 records per workspace.

### Messaging and devices

```js
await TxtFlow.messages.send({
  to: '+639171234567',
  body: 'Your order is ready.',
  deviceId: optionalDeviceId,
  clientMessageId: 'order-1042',
})

const devices = await TxtFlow.devices.list()
// [{ id, name, phoneNumber, active }]
```

`messages.send` requires `messages:send`; `devices.list` requires `devices:read`.
Sending uses the same queue and rate limiting as the dashboard composer. The
message payload records `source: "plugin:<id>"`.

### UI helpers

```js
await TxtFlow.ui.navigate('groups')    // change the sidebar page URL
await TxtFlow.ui.openMessages({ to: '+639171234567' }) // open the core conversation
await TxtFlow.ui.download({ filename: 'contacts.csv', content: csv, mimeType: 'text/csv' })
await TxtFlow.ui.copy(text)
```

Downloads run in the dashboard frame because a sandboxed iframe cannot trigger
them directly. `ui.navigate` accepts only pages declared in the manifest.
`ui.openMessages` requires `messages:send` and opens the Messages screen with the
number selected, creating a new conversation if needed.

## Security model

- Installing a plugin is an admin action and is equivalent to trusting its code
  to run in a sandbox with the declared permissions.
- Plugins cannot use `fetch`, XHR, or WebSocket, and external scripts, styles,
  images, and fonts are blocked by CSP. Use the SDK for records, messaging,
  downloads, and clipboard access. Installing a plugin is still trusting its code
  with the permissions it declares.
- Plugins cannot see other plugins' collections. The API derives the plugin from
  the URL and the collection from that plugin's manifest. The one deliberate
  exception is the declared `contactDirectory`, which core Messages reads to
  label conversations; it is read-only and never exposed to other plugins.
- Cross-workspace access is a 404. The workspace comes from the session and
  `X-Workspace-Id`, never from the plugin.
- Plugin HTML is served with a sandbox CSP, `X-Frame-Options: SAMEORIGIN`, and
  `Cross-Origin-Resource-Policy: cross-origin`. Direct navigation still gets an
  opaque origin through the CSP sandbox directive.
- Plugin records are part of the normal Postgres backup. Uninstall is destructive.

## Limitations

The current system does **not** support binary asset uploads, outbound HTTP from
a plugin, scheduled jobs, webhook subscriptions, or a hosted public registry.
Sharing works by exporting and importing the JSON bundle. An operator-hosted
registry is a natural next step.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `MAX_PLUGIN_REQUEST_BYTES` | `2097152` | Maximum JSON request size for plugin endpoints (manifest + files). |
| `MAX_PLUGIN_BUNDLE_BYTES` | `1048576` | Total text size of one bundle. |
| `MAX_PLUGIN_FILE_BYTES` | `262144` | Size of one plugin file. |
| `MAX_PLUGIN_RECORDS` | `10000` | Records per workspace, per plugin. |
| `PLUGIN_SEND_LIMIT` | `120` | Plugin SMS sends per window. |
| `PLUGIN_SEND_WINDOW_SECONDS` | `60` | Rate-limit window. |

The web container's Nginx config raises the body limit to 2 MB for
`/api/plugins/` and deliberately leaves the sandbox headers to the API.
