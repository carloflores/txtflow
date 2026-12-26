import http from 'node:http'
import crypto from 'node:crypto'
import QRCode from 'qrcode'

const PORT = Number(process.env.PORT || 3000)
const CONFIGURED_BASE_URL = (process.env.PUBLIC_BASE_URL || '').replace(
  /\/+$/,
  '',
)
const PAIRING_TTL_MS = 10 * 60 * 1000
const MAX_BODY_BYTES = 64 * 1024

const pairingCodes = new Map()
const connections = new Map()
const outboundByConnection = new Map()
const inboundMessages = []
const statusUpdates = new Map()
const webhookEvents = []
const heartbeats = new Map()
let messageCounter = 1

function json(res, status, body) {
  const raw = JSON.stringify(body)
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'content-length': Buffer.byteLength(raw),
    'cache-control': 'no-store',
  })
  res.end(raw)
}

function html(res, status, body) {
  res.writeHead(status, {
    'content-type': 'text/html; charset=utf-8',
    'cache-control': 'no-store',
  })
  res.end(body)
}

function randomToken(prefix) {
  return `${prefix}_${crypto.randomBytes(24).toString('base64url')}`
}

async function readJson(req) {
  const chunks = []
  let total = 0
  for await (const chunk of req) {
    total += chunk.length
    if (total > MAX_BODY_BYTES) {
      throw Object.assign(new Error('Request body too large'), { status: 413 })
    }
    chunks.push(chunk)
  }
  if (chunks.length === 0) {
    return {}
  }
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'))
  } catch {
    throw Object.assign(new Error('Request body must be valid JSON'), {
      status: 400,
    })
  }
}

function bearer(req) {
  const header = req.headers.authorization || ''
  return header.startsWith('Bearer ') ? header.slice(7) : ''
}

function requireConnection(req, res, connectionId) {
  const connection = connections.get(connectionId)
  if (!connection || bearer(req) !== connection.gatewayToken) {
    json(res, 401, {
      error: 'unauthorized',
      message: 'The device token is invalid or has been revoked.',
    })
    return null
  }
  return connection
}

function createPairingCode() {
  const code = crypto.randomBytes(18).toString('base64url')
  const expiresAt = Date.now() + PAIRING_TTL_MS
  pairingCodes.set(code, { expiresAt, used: false })
  return { code, expiresAt }
}

function baseUrlFor(req) {
  if (CONFIGURED_BASE_URL) return CONFIGURED_BASE_URL
  return `http://${req.headers.host}`
}

function qrPayloadFor(code, baseUrl) {
  return `txtflow://connect/v1?server=${encodeURIComponent(baseUrl)}&code=${encodeURIComponent(code)}`
}

function connectionSummary(connection) {
  return {
    id: connection.id,
    providerName: 'VetOps Demo Provider',
    createdAt: connection.createdAt,
    device: connection.device,
    outboundQueued: (outboundByConnection.get(connection.id) || []).length,
  }
}

function buildManifest(connection, baseUrl) {
  return {
    protocolVersion: 1,
    connectionId: connection.id,
    provider: { id: 'vetops-demo', name: 'VetOps Demo Provider' },
    gateway: {
      url: `${baseUrl}/txtflow/v1/gateway/${connection.id}`,
      headers: { Authorization: `Bearer ${connection.gatewayToken}` },
    },
    webhook: {
      url: `${baseUrl}/txtflow/v1/webhook/${connection.id}`,
      headers: { Authorization: `Bearer ${connection.webhookToken}` },
    },
    settings: {
      pollingIntervalMinutes: 5,
      whitelist: [],
    },
    capabilities: ['healthCheck', 'heartbeat'],
  }
}

function demoPage() {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>TxtFlow Provider Demo</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 900px; margin: 32px auto; padding: 0 16px; color: #172033; }
    code, pre { background: #f1f5f9; border-radius: 6px; }
    pre { padding: 10px; overflow-x: auto; white-space: pre-wrap; }
    button { padding: 9px 14px; border-radius: 8px; border: 1px solid #cbd5e1; background: #1a73e8; color: white; cursor: pointer; }
    input, textarea { width: 100%; box-sizing: border-box; padding: 8px; margin: 4px 0 12px; }
    section { border: 1px solid #dce3ed; border-radius: 12px; padding: 16px; margin-bottom: 16px; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
    img { max-width: 240px; border: 1px solid #dce3ed; border-radius: 8px; }
    .muted { color: #64748b; font-size: 14px; }
  </style>
</head>
<body>
  <h1>TxtFlow Provider Demo</h1>
  <p class="muted">Demo-only UI for the provider connection protocol. Generate a pairing QR, scan it in TxtFlow Gateway, then queue an SMS.</p>
  <section>
    <h2>1. Pair a phone</h2>
    <button id="generate">Generate pairing QR</button>
    <div id="qr" class="row" style="margin-top: 16px"></div>
  </section>
  <section>
    <h2>2. Queue an outbound SMS</h2>
    <label>Connection ID <input id="connectionId" placeholder="conn_..." /></label>
    <label>Recipient <input id="to" placeholder="+639171234567" /></label>
    <label>Message <textarea id="body" rows="2">Hello from VetOps</textarea></label>
    <button id="send">Queue SMS</button>
  </section>
  <section>
    <h2>Provider state</h2>
    <pre id="state">Loading...</pre>
  </section>
  <script>
    const qrBox = document.getElementById('qr')
    const stateBox = document.getElementById('state')

    document.getElementById('generate').onclick = async () => {
      const response = await fetch('/demo/pairing-codes', { method: 'POST' })
      const data = await response.json()
      qrBox.innerHTML = '<div><img alt="Pairing QR" src="' + data.qrDataUrl + '" /></div>'
        + '<div><p class="muted">Valid for 10 minutes. Scanned only from TxtFlow Gateway → Scan pairing QR.</p><pre>'
        + data.qrPayload + '</pre></div>'
      document.getElementById('connectionId').value = ''
    }

    document.getElementById('send').onclick = async () => {
      const response = await fetch('/demo/messages', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({
          connectionId: document.getElementById('connectionId').value.trim(),
          to: document.getElementById('to').value.trim(),
          body: document.getElementById('body').value.trim(),
        }),
      })
      const data = await response.json()
      if (!response.ok) alert(data.message || 'Could not queue message')
      await refresh()
    }

    async function refresh() {
      const response = await fetch('/demo/state')
      const data = await response.json()
      stateBox.textContent = JSON.stringify(data, null, 2)
      if (!document.getElementById('connectionId').value && data.connections.length > 0) {
        document.getElementById('connectionId').value = data.connections[0].id
      }
    }
    refresh()
    setInterval(refresh, 3000)
  </script>
</body>
</html>`
}

async function handle(req, res) {
  const baseUrl = baseUrlFor(req)
  const url = new URL(req.url, baseUrl)
  const path = url.pathname

  try {
    if (req.method === 'GET' && path === '/') {
      return html(res, 200, demoPage())
    }

    if (req.method === 'POST' && path === '/demo/pairing-codes') {
      const { code, expiresAt } = createPairingCode()
      const qrPayload = qrPayloadFor(code, baseUrl)
      const qrDataUrl = await QRCode.toDataURL(qrPayload, { margin: 1, width: 480 })
      return json(res, 201, {
        code,
        qrPayload,
        qrDataUrl,
        expiresAt: new Date(expiresAt).toISOString(),
      })
    }

    if (req.method === 'GET' && path === '/demo/state') {
      return json(res, 200, {
        connections: [...connections.values()].map(connectionSummary),
        inbound: inboundMessages.slice(-20),
        statuses: Object.fromEntries(statusUpdates),
        webhookEvents: webhookEvents.slice(-20),
        heartbeats: Object.fromEntries(
          [...heartbeats.entries()].map(([id, value]) => [id, value]),
        ),
      })
    }

    if (req.method === 'POST' && path === '/demo/messages') {
      const body = await readJson(req)
      const connectionId = String(body.connectionId || '').trim()
      const to = String(body.to || '').trim()
      const text = String(body.body || '').trim()
      if (!connections.has(connectionId)) {
        return json(res, 404, { message: 'Pair a phone first.' })
      }
      if (!to || !text) {
        return json(res, 400, { message: 'Recipient and message are required.' })
      }
      const message = {
        id: `msg_${messageCounter++}`,
        address: to,
        body: text,
        queuedAt: new Date().toISOString(),
      }
      const queue = outboundByConnection.get(connectionId) || []
      queue.push(message)
      outboundByConnection.set(connectionId, queue)
      return json(res, 201, message)
    }

    if (req.method === 'POST' && path === '/txtflow/v1/pair') {
      const body = await readJson(req)
      if (body.protocolVersion !== 1) {
        return json(res, 400, {
          error: 'unsupported_protocol',
          message: 'Only protocolVersion 1 is supported.',
        })
      }
      const code = String(body.code || '').trim()
      const pending = pairingCodes.get(code)
      if (!pending) {
        return json(res, 400, {
          error: 'invalid_code',
          message: 'Pairing code is invalid.',
        })
      }
      if (pending.used || pending.expiresAt < Date.now()) {
        return json(res, 410, {
          error: 'code_expired',
          message: 'This pairing code has already been used or has expired.',
        })
      }
      pending.used = true

      const id = `conn_${crypto.randomBytes(8).toString('hex')}`
      const connection = {
        id,
        gatewayToken: randomToken('tfg'),
        webhookToken: randomToken('tfw'),
        createdAt: new Date().toISOString(),
        device: {
          id: String(body.device?.id || ''),
          name: String(body.device?.name || 'Android gateway'),
          platform: String(body.device?.platform || 'android'),
          appVersion: String(body.device?.appVersion || ''),
          model: body.device?.model ? String(body.device.model) : null,
        },
      }
      connections.set(id, connection)
      outboundByConnection.set(id, [])
      return json(res, 201, buildManifest(connection, baseUrl))
    }

    const gatewayMatch = path.match(
      /^\/txtflow\/v1\/gateway\/([^/]+)(?:\/(.*))?$/,
    )
    if (gatewayMatch) {
      const connection = requireConnection(req, res, gatewayMatch[1])
      if (!connection) return
      const action = gatewayMatch[2] || ''

      if (req.method === 'GET' && action === 'health-check') {
        return json(res, 200, { ok: true })
      }

      if (req.method === 'GET' && action === 'messages') {
        const queue = outboundByConnection.get(connection.id) || []
        // Demo-only claim: hand queued messages to the device once.
        outboundByConnection.set(connection.id, [])
        return json(res, 200, queue)
      }

      if (req.method === 'POST' && action === 'inbound') {
        const body = await readJson(req)
        const id = String(body.id || '').trim()
        const from = String(body.from || '').trim()
        const text = String(body.body || '')
        if (!id || !from || !text) {
          return json(res, 400, {
            error: 'invalid_inbound',
            message: 'id, from, and body are required.',
          })
        }
        if (!inboundMessages.some((message) => message.id === id)) {
          inboundMessages.push({
            id,
            from,
            body: text,
            receivedAt: body.receivedAt || new Date().toISOString(),
            connectionId: connection.id,
          })
        }
        return json(res, 201, { accepted: true, id })
      }

      if (req.method === 'POST' && action === 'message/status') {
        const body = await readJson(req)
        const id = String(body.id || '').trim()
        const status = String(body.status || '')
        if (!id || !['sent', 'delivered', 'failed'].includes(status)) {
          return json(res, 400, {
            error: 'invalid_status',
            message: 'id and a valid status are required.',
          })
        }
        statusUpdates.set(id, {
          id,
          status,
          ...(body.errorMessage ? { errorMessage: String(body.errorMessage) } : {}),
          updatedAt: new Date().toISOString(),
        })
        return json(res, 200, { updated: true, id, status })
      }

      if (req.method === 'POST' && action === 'heartbeat') {
        const body = await readJson(req)
        heartbeats.set(connection.id, {
          lastSeenAt: new Date().toISOString(),
          serviceRunning: body.serviceRunning === true,
          isOnline: body.isOnline === true,
        })
        return json(res, 200, { ok: true })
      }

      return json(res, 404, {
        error: 'not_found',
        message: 'Unknown gateway endpoint.',
      })
    }

    const webhookMatch = path.match(/^\/txtflow\/v1\/webhook\/([^/]+)$/)
    if (webhookMatch && req.method === 'POST') {
      const connection = connections.get(webhookMatch[1])
      if (!connection || bearer(req) !== connection.webhookToken) {
        return json(res, 401, {
          error: 'unauthorized',
          message: 'Invalid webhook token.',
        })
      }
      const body = await readJson(req)
      webhookEvents.push(body)
      if (webhookEvents.length > 100) webhookEvents.shift()
      return json(res, 200, { received: true })
    }

    return json(res, 404, { error: 'not_found', message: 'Not found.' })
  } catch (error) {
    const status = Number(error?.status) || 500
    if (status >= 500) {
      console.error(error)
    }
    return json(res, status, {
      error: status >= 500 ? 'internal_error' : 'bad_request',
      message: status >= 500 ? 'Unexpected server error.' : error.message,
    })
  }
}

export function createProviderServer() {
  return http.createServer((req, res) => {
    void handle(req, res)
  })
}

const isMain =
  process.argv[1] &&
  import.meta.url === new URL(`file://${process.argv[1]}`).href
if (isMain) {
  const server = createProviderServer()
  server.listen(PORT, () => {
    const baseUrl = CONFIGURED_BASE_URL || `http://localhost:${PORT}`
    console.log(`VetOps demo provider listening on ${baseUrl}`)
    console.log(`Open ${baseUrl} to generate a pairing QR.`)
  })
}
