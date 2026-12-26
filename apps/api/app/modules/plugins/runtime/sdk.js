/*
 * TxtFlow plugin SDK.
 *
 * This file is served by the TxtFlow API and loaded inside the sandboxed plugin
 * iframe. It only talks to the parent dashboard through postMessage; it has no
 * access to the dashboard DOM, cookies, or API directly.
 */
(function () {
  'use strict'

  var pending = new Map()
  var listeners = new Map()
  var initPayload = null
  var requestCounter = 0
  var readyResolve
  var ready = new Promise(function (resolve) {
    readyResolve = resolve
  })

  function post(message) {
    window.parent.postMessage(message, '*')
  }

  function emit(event, payload) {
    var handlers = listeners.get(event) || []
    handlers.slice().forEach(function (handler) {
      try {
        handler(payload)
      } catch (error) {
        console.error('TxtFlow plugin handler failed:', error)
      }
    })
  }

  function on(event, handler) {
    if (typeof handler !== 'function') {
      throw new TypeError('TxtFlow.on expects a function.')
    }
    var handlers = listeners.get(event) || []
    handlers.push(handler)
    listeners.set(event, handlers)
    return function () {
      listeners.set(
        event,
        (listeners.get(event) || []).filter(function (item) {
          return item !== handler
        }),
      )
    }
  }

  function request(method, params) {
    return new Promise(function (resolve, reject) {
      var id = Date.now().toString(36) + '-' + (++requestCounter).toString(36)
      var timer = setTimeout(function () {
        pending.delete(id)
        reject(new Error('The dashboard did not respond in time.'))
      }, 30000)

      pending.set(id, { resolve: resolve, reject: reject, timer: timer })
      post({ type: 'txtflow:request', id: id, method: method, params: params || {} })
    })
  }

  function toError(payload) {
    var error = new Error(
      payload && typeof payload.message === 'string'
        ? payload.message
        : 'The plugin request failed.',
    )
    if (payload && payload.code) error.code = payload.code
    if (payload && typeof payload.status === 'number') error.status = payload.status
    return error
  }

  function applyTheme(theme) {
    if (!theme) return
    var root = document.documentElement
    Object.keys(theme).forEach(function (key) {
      var value = theme[key]
      if (value === null || value === undefined) return
      var cssName = key
        .replace(/([a-z0-9])([A-Z])/g, '$1-$2')
        .replace(/_/g, '-')
        .toLowerCase()
      root.style.setProperty('--tf-' + cssName, String(value))
    })
  }

  function collectionOptions(collection, options) {
    var params = Object.assign({}, options || {})
    params.collection = collection
    return params
  }

  var records = {
    list: function (collection, options) {
      return request('records.list', collectionOptions(collection, options))
    },
    get: function (collection, id) {
      return request('records.get', { collection: collection, id: id })
    },
    create: function (collection, data) {
      return request('records.create', { collection: collection, data: data })
    },
    update: function (collection, id, data) {
      return request('records.update', { collection: collection, id: id, data: data })
    },
    remove: function (collection, id) {
      return request('records.delete', { collection: collection, id: id })
    },
    createMany: function (collection, items) {
      return request('records.createMany', { collection: collection, items: items })
    },
    removeMany: function (collection, ids) {
      return request('records.deleteMany', { collection: collection, ids: ids })
    },
  }

  var messages = {
    send: function (payload) {
      return request('messages.send', payload || {})
    },
  }

  var devices = {
    list: function () {
      return request('devices.list')
    },
  }

  var ui = {
    navigate: function (page) {
      return request('ui.navigate', { page: page })
    },
    openMessages: function (options) {
      return request('ui.openMessages', options || {})
    },
    download: function (options) {
      return request('ui.download', options || {})
    },
    copy: function (text) {
      return request('ui.copy', { text: text })
    },
  }

  window.addEventListener('message', function (event) {
    var data = event.data
    if (!data || typeof data !== 'object') return

    if (data.type === 'txtflow:init') {
      initPayload = data.payload || {}
      applyTheme(initPayload.theme)
      if (initPayload.plugin && initPayload.plugin.id) {
        document.documentElement.setAttribute('data-plugin-id', initPayload.plugin.id)
      }
      readyResolve(initPayload)
      emit('init', initPayload)
      return
    }

    if (data.type === 'txtflow:response') {
      var requestState = pending.get(data.id)
      if (!requestState) return
      clearTimeout(requestState.timer)
      pending.delete(data.id)
      if (data.ok) {
        requestState.resolve(data.result)
      } else {
        requestState.reject(toError(data.error))
      }
      return
    }

    if (data.type === 'txtflow:navigate') {
      emit('navigate', data.page || '')
    }
  })

  window.TxtFlow = {
    ready: ready,
    on: on,
    init: function () {
      return initPayload
    },
    records: records,
    messages: messages,
    devices: devices,
    ui: ui,
  }

  post({ type: 'txtflow:ready' })
})()
