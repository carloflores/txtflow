import assert from 'node:assert/strict'
import test from 'node:test'

import { createProviderServer } from './server.js'

async function startServer() {
  const server = createProviderServer()
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve))
  const { port } = server.address()
  return {
    server,
    baseUrl: `http://127.0.0.1:${port}`,
  }
}

async function request(baseUrl, path, options = {}) {
  const response = await fetch(`${baseUrl}${path}`, {
    ...options,
    headers: {
      ...(options.body ? { 'content-type': 'application/json' } : {}),
      ...(options.headers || {}),
    },
  })
  const text = await response.text()
  let body = null
  if (text) {
    try {
      body = JSON.parse(text)
    } catch {
      body = text
    }
  }
  return { response, body }
}

test('pair, queue, inbound, status, heartbeat, and webhook flow', async (t) => {
  const { server, baseUrl } = await startServer()
  t.after(() => server.close())

  const pairingResponse = await request(baseUrl, '/demo/pairing-codes', {
    method: 'POST',
  })
  assert.equal(pairingResponse.response.status, 201)
  assert.match(
    pairingResponse.body.qrPayload,
    /^txtflow:\/\/connect\/v1\?server=.+&code=.+$/,
  )

  const pair = await request(baseUrl, '/txtflow/v1/pair', {
    method: 'POST',
    body: JSON.stringify({
      protocolVersion: 1,
      code: pairingResponse.body.code,
      device: {
        id: 'device_1',
        name: 'Front desk phone',
        platform: 'android',
        appVersion: '1.4.0',
      },
    }),
  })
  assert.equal(pair.response.status, 201)
  assert.equal(pair.body.protocolVersion, 1)
  assert.equal(pair.body.provider.name, 'VetOps Demo Provider')
  assert.match(pair.body.gateway.url, /\/txtflow\/v1\/gateway\/conn_/)
  assert.match(pair.body.gateway.headers.Authorization, /^Bearer /)
  assert.deepEqual(pair.body.capabilities, ['healthCheck', 'heartbeat'])

  const reused = await request(baseUrl, '/txtflow/v1/pair', {
    method: 'POST',
    body: JSON.stringify({
      protocolVersion: 1,
      code: pairingResponse.body.code,
      device: { id: 'device_2' },
    }),
  })
  assert.equal(reused.response.status, 410)

  const gatewayPath = new URL(pair.body.gateway.url).pathname
  const gatewayHeaders = pair.body.gateway.headers
  const connectionId = pair.body.connectionId

  const health = await request(baseUrl, `${gatewayPath}/health-check`, {
    headers: gatewayHeaders,
  })
  assert.equal(health.response.status, 200)

  const unauthorized = await request(baseUrl, `${gatewayPath}/messages`)
  assert.equal(unauthorized.response.status, 401)

  const queued = await request(baseUrl, '/demo/messages', {
    method: 'POST',
    body: JSON.stringify({
      connectionId,
      to: '+639171234567',
      body: 'Hello from VetOps',
    }),
  })
  assert.equal(queued.response.status, 201)
  assert.equal(queued.body.id, 'msg_1')

  const pulled = await request(baseUrl, `${gatewayPath}/messages`, {
    headers: gatewayHeaders,
  })
  assert.equal(pulled.response.status, 200)
  assert.deepEqual(
    pulled.body.map((message) => ({
      id: message.id,
      address: message.address,
      body: message.body,
    })),
    [
      {
        id: 'msg_1',
        address: '+639171234567',
        body: 'Hello from VetOps',
      },
    ],
  )

  const inbound = await request(baseUrl, `${gatewayPath}/inbound`, {
    method: 'POST',
    headers: gatewayHeaders,
    body: JSON.stringify({
      id: 'inbound_1',
      from: '+639171234567',
      body: 'Confirmed',
      receivedAt: '2026-12-22T10:00:00.000Z',
    }),
  })
  assert.equal(inbound.response.status, 201)
  assert.equal(inbound.body.accepted, true)

  const duplicateInbound = await request(baseUrl, `${gatewayPath}/inbound`, {
    method: 'POST',
    headers: gatewayHeaders,
    body: JSON.stringify({
      id: 'inbound_1',
      from: '+639171234567',
      body: 'Confirmed',
    }),
  })
  assert.equal(duplicateInbound.response.status, 201)

  const status = await request(baseUrl, `${gatewayPath}/message/status`, {
    method: 'POST',
    headers: gatewayHeaders,
    body: JSON.stringify({ id: 'msg_1', status: 'delivered' }),
  })
  assert.equal(status.response.status, 200)
  assert.equal(status.body.updated, true)

  const heartbeat = await request(baseUrl, `${gatewayPath}/heartbeat`, {
    method: 'POST',
    headers: gatewayHeaders,
    body: JSON.stringify({ serviceRunning: true, isOnline: true }),
  })
  assert.equal(heartbeat.response.status, 200)

  const webhook = await request(baseUrl, new URL(pair.body.webhook.url).pathname, {
    method: 'POST',
    headers: pair.body.webhook.headers,
    body: JSON.stringify({
      type: 'message.received',
      message: { phoneNumber: '+639171234567', body: 'Confirmed' },
    }),
  })
  assert.equal(webhook.response.status, 200)
  assert.equal(webhook.body.received, true)

  const state = await request(baseUrl, '/demo/state')
  assert.equal(state.body.connections.length, 1)
  assert.equal(state.body.inbound.length, 1)
  assert.equal(state.body.statuses.msg_1.status, 'delivered')
  assert.equal(state.body.webhookEvents.length, 1)
  assert.equal(state.body.heartbeats[connectionId].isOnline, true)
})
