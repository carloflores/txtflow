(function () {
  'use strict'

  if (!window.TxtFlow) {
    document.getElementById('view').innerHTML =
      '<div class="banner is-error">The TxtFlow plugin runtime did not load. Reload the page.</div>'
    return
  }

  var SDK = window.TxtFlow
  var view = document.getElementById('view')
  var headActions = document.getElementById('head-actions')
  var modalRoot = document.getElementById('modal-root')
  var toastEl = document.getElementById('toast')
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.tab'))

  var state = {
    ready: false,
    loading: true,
    error: '',
    notice: '',
    tab: 'contacts',
    query: '',
    selected: new Set(),
    activeGroupId: null,
    contacts: [],
    groups: [],
    memberships: [],
    devices: null,
    deviceError: '',
  }

  var toastTimer = null
  var loadPromise = null
  var confirmResolver = null
  var pickerRefresh = null

  var ICONS = {
    search: '<circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.4-3.4"></path>',
    plus: '<path d="M12 5v14M5 12h14"></path>',
    upload: '<path d="M12 16V4m0 0L7 9m5-5 5 5"></path><path d="M5 20h14"></path>',
    download: '<path d="M12 4v12m0 0 5-5m-5 5-5-5"></path><path d="M5 20h14"></path>',
    users:
      '<path d="M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20"></path><circle cx="9.5" cy="7.5" r="3.5"></circle><path d="M20 20v-1.5a4 4 0 0 0-3-3.87"></path><path d="M16 4.13a3.5 3.5 0 0 1 0 6.74"></path>',
    folder:
      '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"></path>',
    message:
      '<path d="M21 12a8 8 0 0 1-8 8H7l-4 3V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8Z"></path>',
    edit: '<path d="M12 20h9"></path><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"></path>',
    trash:
      '<path d="M3 6h18"></path><path d="M8 6V4h8v2"></path><path d="M6 6l1 14h10l1-14"></path><path d="M10 11v5M14 11v5"></path>',
    x: '<path d="m6 6 12 12M18 6 6 18"></path>',
    left: '<path d="M19 12H5m0 0 6-6m-6 6 6 6"></path>',
    check: '<path d="m5 12 4 4L19 6"></path>',
    alert:
      '<circle cx="12" cy="12" r="9"></circle><path d="M12 7v6"></path><path d="M12 17h.01"></path>',
    device:
      '<rect x="7" y="2" width="10" height="20" rx="2"></rect><path d="M11 18h2"></path>',
    people:
      '<circle cx="9" cy="8" r="3"></circle><path d="M3 20a6 6 0 0 1 12 0"></path><path d="M16 5.5a3 3 0 0 1 0 5"></path><path d="M17 14a5 5 0 0 1 4 5"></path>',
  }

  function icon(name) {
    return (
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" ' +
      'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      (ICONS[name] || '') +
      '</svg>'
    )
  }

  function esc(value) {
    return String(value === null || value === undefined ? '' : value).replace(
      /[&<>"']/g,
      function (character) {
        return {
          '&': '&amp;',
          '<': '&lt;',
          '>': '&gt;',
          '"': '&quot;',
          "'": '&#39;',
        }[character]
      },
    )
  }

  function escAttr(value) {
    return esc(value)
  }

  function nameOf(contact) {
    return (contact && contact.data && contact.data.name) || 'Unnamed contact'
  }

  function phoneOf(contact) {
    return (contact && contact.data && contact.data.phoneNumber) || ''
  }

  function emailOf(contact) {
    return (contact && contact.data && contact.data.email) || ''
  }

  function companyOf(contact) {
    return (contact && contact.data && contact.data.company) || ''
  }

  function initials(name) {
    var parts = String(name || '?')
      .trim()
      .split(/\s+/)
      .slice(0, 2)
    return (
      parts
        .map(function (part) {
          return part.charAt(0)
        })
        .join('')
        .toUpperCase() || '?'
    )
  }

  function toneFor(name) {
    var total = 0
    String(name || '')
      .split('')
      .forEach(function (character) {
        total += character.charCodeAt(0)
      })
    return 'tone-' + (total % 6)
  }

  function avatar(contact, sizeClass) {
    return (
      '<span class="avatar ' +
      toneFor(nameOf(contact)) +
      (sizeClass ? ' ' + sizeClass : '') +
      '">' +
      esc(initials(nameOf(contact))) +
      '</span>'
    )
  }

  function phoneKey(value) {
    return String(value || '').replace(/\D/g, '')
  }

  function byName(a, b) {
    return nameOf(a).localeCompare(nameOf(b), undefined, { sensitivity: 'base' })
  }

  function getContact(id) {
    return (
      state.contacts.find(function (contact) {
        return contact.id === id
      }) || null
    )
  }

  function getGroup(id) {
    return (
      state.groups.find(function (group) {
        return group.id === id
      }) || null
    )
  }

  function contactGroups(contactId) {
    var groupIds = new Set(
      state.memberships
        .filter(function (membership) {
          return membership.data.contactId === contactId
        })
        .map(function (membership) {
          return membership.data.groupId
        }),
    )
    return state.groups.filter(function (group) {
      return groupIds.has(group.id)
    })
  }

  function groupMemberEntries(groupId) {
    var entries = []
    state.memberships.forEach(function (membership) {
      if (membership.data.groupId !== groupId) return
      var contact = getContact(membership.data.contactId)
      if (contact) entries.push({ membership: membership, contact: contact })
    })
    entries.sort(function (a, b) {
      return byName(a.contact, b.contact)
    })
    return entries
  }

  function memberIds(groupId) {
    return new Set(
      state.memberships
        .filter(function (membership) {
          return membership.data.groupId === groupId
        })
        .map(function (membership) {
          return membership.data.contactId
        }),
    )
  }

  function filteredContacts() {
    var term = state.query.trim().toLowerCase()
    return state.contacts.slice().sort(byName).filter(function (contact) {
      if (!term) return true
      var haystack = [
        nameOf(contact),
        phoneOf(contact),
        emailOf(contact),
        companyOf(contact),
        contactGroups(contact.id)
          .map(function (group) {
            return group.data.name || ''
          })
          .join(' '),
      ]
        .join(' ')
        .toLowerCase()
      return haystack.indexOf(term) !== -1
    })
  }

  function friendlyError(error) {
    if (!error) return 'Something went wrong.'
    if (error.status === 429) {
      return error.message || 'Too many messages. Wait a moment and try again.'
    }
    return error.message || 'Something went wrong.'
  }

  function notify(message, tone) {
    toastEl.textContent = message
    toastEl.className = 'toast' + (tone ? ' is-' + tone : '')
    toastEl.hidden = false
    if (toastTimer) window.clearTimeout(toastTimer)
    toastTimer = window.setTimeout(function () {
      toastEl.hidden = true
    }, 3600)
  }

  function makeClientId(index) {
    return (
      'contacts-' +
      Date.now().toString(36) +
      '-' +
      index +
      '-' +
      Math.random().toString(36).slice(2, 7)
    )
  }

  async function createManyRecords(collection, items) {
    for (var start = 0; start < items.length; start += 500) {
      await SDK.records.createMany(collection, items.slice(start, start + 500))
    }
  }

  async function removeManyRecords(collection, ids) {
    for (var start = 0; start < ids.length; start += 500) {
      await SDK.records.removeMany(collection, ids.slice(start, start + 500))
    }
  }

  /* ── Data loading ───────────────────────────────────────────────────── */

  async function fetchAll(collection) {
    var items = []
    var offset = 0
    for (;;) {
      var page = await SDK.records.list(collection, {
        limit: 200,
        offset: offset,
        sort: 'createdAt',
      })
      items = items.concat(page.items || [])
      offset += (page.items || []).length
      if (!page.items || !page.items.length || offset >= page.total || offset >= 10000) {
        break
      }
    }
    return items
  }

  function loadData(silent) {
    if (loadPromise) return loadPromise
    if (!silent) state.loading = true
    state.error = ''
    render()

    loadPromise = (async function () {
      try {
        var results = await Promise.all([
          fetchAll('contacts'),
          fetchAll('groups'),
          fetchAll('memberships'),
        ])
        state.contacts = results[0]
        state.groups = results[1]
        state.memberships = results[2]
        var validContacts = new Set(
          state.contacts.map(function (contact) {
            return contact.id
          }),
        )
        state.selected.forEach(function (id) {
          if (!validContacts.has(id)) state.selected.delete(id)
        })
        if (state.activeGroupId && !getGroup(state.activeGroupId)) {
          state.activeGroupId = null
        }
        state.error = ''
      } catch (error) {
        state.error = friendlyError(error)
      }
    })()
      .finally(function () {
        loadPromise = null
        state.loading = false
        state.ready = true
        render()
      })
    return loadPromise
  }

  /* ── Rendering ──────────────────────────────────────────────────────── */

  function render() {
    tabs.forEach(function (tab) {
      var active = tab.dataset.tab === state.tab
      tab.classList.toggle('is-active', active)
      tab.setAttribute('aria-current', active ? 'page' : 'false')
    })

    if (!state.ready && state.loading) {
      headActions.innerHTML = ''
      view.innerHTML = '<div class="loading">Loading your address book…</div>'
      return
    }

    headActions.innerHTML = headActionsMarkup()

    if (state.error && !state.contacts.length && !state.groups.length) {
      view.innerHTML =
        '<div class="empty"><div class="empty-icon">' +
        icon('alert') +
        '</div><h3>Could not load contacts</h3><p>' +
        esc(state.error) +
        '</p><div class="empty-actions"><button class="btn btn-secondary" type="button" data-action="retry-load">Try again</button></div></div>'
      return
    }

    if (state.tab === 'groups') {
      renderGroups()
    } else {
      renderContacts()
    }
  }

  function noticesMarkup() {
    var html = ''
    if (state.error) {
      html +=
        '<div class="banner is-error">' + icon('alert') + '<span>' + esc(state.error) + '</span></div>'
    }
    if (state.notice) {
      html +=
        '<div class="banner is-success">' +
        icon('check') +
        '<span>' +
        esc(state.notice) +
        '</span></div>'
    }
    return html
  }

  function headActionsMarkup() {
    if (state.tab === 'contacts') {
      return (
        '<button class="btn btn-secondary" type="button" data-action="import-csv">' +
        icon('upload') +
        '<span>Import CSV</span></button>' +
        '<button class="btn btn-secondary" type="button" data-action="export-csv">' +
        icon('download') +
        '<span>Export</span></button>' +
        '<button class="btn btn-primary" type="button" data-action="new-contact">' +
        icon('plus') +
        '<span>New contact</span></button>'
      )
    }
    if (state.tab === 'groups' && !state.activeGroupId) {
      return (
        '<button class="btn btn-primary" type="button" data-action="new-group">' +
        icon('plus') +
        '<span>New group</span></button>'
      )
    }
    return ''
  }

  function renderContacts() {
    view.innerHTML =
      noticesMarkup() +
      '<div class="toolbar">' +
      '<label class="search">' +
      icon('search') +
      '<span class="sr-only">Search contacts</span>' +
      '<input id="contact-search" type="search" autocomplete="off" placeholder="Search name, number, email, or group" value="' +
      escAttr(state.query) +
      '">' +
      '</label>' +
      '<span class="result-count" id="contact-count"></span>' +
      '</div>' +
      '<div id="contacts-results"></div>'
    renderContactResults()
  }

  function renderContactResults() {
    var results = document.getElementById('contacts-results')
    if (!results) return
    var list = filteredContacts()
    var count = document.getElementById('contact-count')
    if (count) {
      count.textContent = state.query
        ? list.length + ' of ' + state.contacts.length + ' contacts'
        : state.contacts.length + ' contact' + (state.contacts.length === 1 ? '' : 's')
    }

    if (!state.contacts.length) {
      results.innerHTML =
        '<div class="table-card"><div class="empty">' +
        '<div class="empty-icon">' +
        icon('users') +
        '</div><h3>No contacts yet</h3>' +
        '<p>Add a contact or import a CSV with name, phone number, email, company, and notes.</p>' +
        '<div class="empty-actions">' +
        '<button class="btn btn-primary" type="button" data-action="new-contact">' +
        icon('plus') +
        'Add contact</button>' +
        '<button class="btn btn-secondary" type="button" data-action="import-csv">' +
        icon('upload') +
        'Import CSV</button>' +
        '</div></div></div>'
      return
    }

    if (!list.length) {
      results.innerHTML =
        '<div class="table-card"><div class="empty"><div class="empty-icon">' +
        icon('search') +
        '</div><h3>No matches</h3><p>No contact matches “' +
        esc(state.query) +
        '”.</p><div class="empty-actions"><button class="btn btn-secondary" type="button" data-action="clear-search">Clear search</button></div></div></div>'
      return
    }

    var allSelected = list.every(function (contact) {
      return state.selected.has(contact.id)
    })
    var rows = list
      .map(function (contact) {
        var checked = state.selected.has(contact.id)
        var groups = contactGroups(contact.id)
        var chips = groups.length
          ? groups
              .slice(0, 2)
              .map(function (group) {
                return '<span class="chip is-violet">' + esc(group.data.name) + '</span>'
              })
              .join('') +
            (groups.length > 2 ? '<span class="chip">+' + (groups.length - 2) + '</span>' : '')
          : '<span class="muted">No group</span>'
        var subline = [companyOf(contact), emailOf(contact)].filter(Boolean).join(' · ')
        return (
          '<div class="table-row">' +
          '<span class="check"><input type="checkbox" data-select-contact="' +
          escAttr(contact.id) +
          '"' +
          (checked ? ' checked' : '') +
          ' aria-label="Select ' +
          escAttr(nameOf(contact)) +
          '"></span>' +
          '<button class="person" type="button" data-action="edit-contact" data-id="' +
          escAttr(contact.id) +
          '">' +
          avatar(contact) +
          '<span class="person-copy"><span class="person-name">' +
          esc(nameOf(contact)) +
          '</span>' +
          (subline
            ? '<span class="person-meta">' + esc(subline) + '</span>'
            : '<span class="person-meta">Contact</span>') +
          '</span></button>' +
          '<div class="cell phone">' +
          (phoneOf(contact) ? esc(phoneOf(contact)) : '<span class="muted">No number</span>') +
          '</div>' +
          '<div class="cell groups"><span class="chips">' +
          chips +
          '</span></div>' +
          '<div class="row-actions">' +
          '<button class="icon-btn" type="button" data-action="message-contact" data-id="' +
          escAttr(contact.id) +
          '" title="Open conversation" aria-label="Open conversation with ' +
          escAttr(nameOf(contact)) +
          '">' +
          icon('message') +
          '</button>' +
          '<button class="icon-btn" type="button" data-action="edit-contact" data-id="' +
          escAttr(contact.id) +
          '" title="Edit contact" aria-label="Edit ' +
          escAttr(nameOf(contact)) +
          '">' +
          icon('edit') +
          '</button>' +
          '<button class="icon-btn is-danger" type="button" data-action="delete-contact" data-id="' +
          escAttr(contact.id) +
          '" title="Delete contact" aria-label="Delete ' +
          escAttr(nameOf(contact)) +
          '">' +
          icon('trash') +
          '</button>' +
          '</div></div>'
        )
      })
      .join('')

    results.innerHTML =
      selectionMarkup() +
      '<div class="table-card">' +
      '<div class="table-head">' +
      '<span class="check"><input type="checkbox" id="select-all-contacts"' +
      (allSelected ? ' checked' : '') +
      ' aria-label="Select all visible contacts"></span>' +
      '<span>Contact</span><span>Phone</span><span>Groups</span><span></span>' +
      '</div>' +
      rows +
      '</div>'

    var selectAll = document.getElementById('select-all-contacts')
    if (selectAll) {
      selectAll.indeterminate = !allSelected && list.some(function (contact) {
        return state.selected.has(contact.id)
      })
    }
  }

  function selectionMarkup() {
    if (!state.selected.size) return ''
    return (
      '<div class="bulkbar"><strong>' +
      state.selected.size +
      ' selected</strong>' +
      '<button class="btn btn-sm" type="button" data-action="bulk-message">' +
      icon('message') +
      'Message</button>' +
      '<button class="btn btn-sm" type="button" data-action="bulk-add-group">' +
      icon('folder') +
      'Add to group</button>' +
      '<span class="spacer"></span>' +
      '<button class="link-btn" type="button" data-action="clear-selection">Clear</button></div>'
    )
  }

  function renderGroups() {
    if (state.activeGroupId) {
      var active = getGroup(state.activeGroupId)
      if (active) {
        renderGroupDetail(active)
        return
      }
      state.activeGroupId = null
    }

    if (!state.groups.length) {
      view.innerHTML =
        noticesMarkup() +
        '<div class="table-card"><div class="empty"><div class="empty-icon">' +
        icon('folder') +
        '</div><h3>No groups yet</h3><p>Create a group to text several people at once or keep your contacts organised.</p>' +
        '<div class="empty-actions"><button class="btn btn-primary" type="button" data-action="new-group">' +
        icon('plus') +
        'Create a group</button></div></div></div>'
      return
    }

    var cards = state.groups
      .slice()
      .sort(function (a, b) {
        return String(a.data.name || '').localeCompare(String(b.data.name || ''), undefined, {
          sensitivity: 'base',
        })
      })
      .map(function (group) {
        var entries = groupMemberEntries(group.id)
        var avatars = entries
          .slice(0, 4)
          .map(function (entry) {
            return avatar(entry.contact)
          })
          .join('')
        var more =
          entries.length > 4 ? '<span class="more">+' + (entries.length - 4) + '</span>' : ''
        return (
          '<article class="group-card">' +
          '<button class="group-main" type="button" data-action="open-group" data-id="' +
          escAttr(group.id) +
          '"><span class="group-icon">' +
          icon('folder') +
          '</span><span><span class="group-name">' +
          esc(group.data.name) +
          '</span><span class="group-desc">' +
          esc(group.data.description || 'No description') +
          '</span></span></button>' +
          '<div class="group-footer"><span class="avatar-stack">' +
          avatars +
          more +
          '</span><span class="muted">' +
          entries.length +
          ' member' +
          (entries.length === 1 ? '' : 's') +
          '</span>' +
          '<span class="row-actions">' +
          '<button class="icon-btn" type="button" data-action="message-group" data-id="' +
          escAttr(group.id) +
          '" title="Message group" aria-label="Message ' +
          escAttr(group.data.name) +
          '">' +
          icon('message') +
          '</button>' +
          '<button class="icon-btn" type="button" data-action="edit-group" data-id="' +
          escAttr(group.id) +
          '" title="Edit group" aria-label="Edit ' +
          escAttr(group.data.name) +
          '">' +
          icon('edit') +
          '</button>' +
          '<button class="icon-btn is-danger" type="button" data-action="delete-group" data-id="' +
          escAttr(group.id) +
          '" title="Delete group" aria-label="Delete ' +
          escAttr(group.data.name) +
          '">' +
          icon('trash') +
          '</button></span></div></article>'
        )
      })
      .join('')

    view.innerHTML =
      noticesMarkup() +
      '<div class="toolbar"><span class="result-count">' +
      state.groups.length +
      ' group' +
      (state.groups.length === 1 ? '' : 's') +
      '</span></div><div class="group-grid">' +
      cards +
      '</div>'
  }

  function renderGroupDetail(group) {
    var entries = groupMemberEntries(group.id)
    var members = entries.length
      ? entries
          .map(function (entry) {
            return (
              '<div class="member-row">' +
              avatar(entry.contact) +
              '<div class="person-copy"><span class="person-name">' +
              esc(nameOf(entry.contact)) +
              '</span><span class="person-meta">' +
              esc(phoneOf(entry.contact) || 'No number') +
              '</span></div>' +
              '<div class="cell">' +
              esc(emailOf(entry.contact)) +
              '</div>' +
              '<button class="icon-btn is-danger" type="button" data-action="remove-member" data-id="' +
              escAttr(entry.membership.id) +
              '" title="Remove from group" aria-label="Remove ' +
              escAttr(nameOf(entry.contact)) +
              ' from ' +
              escAttr(group.data.name) +
              '">' +
              icon('x') +
              '</button></div>'
            )
          })
          .join('')
      : '<div class="empty"><div class="empty-icon">' +
        icon('people') +
        '</div><h3>No members yet</h3><p>Add contacts to this group, then message everyone at once.</p>' +
        '<div class="empty-actions"><button class="btn btn-secondary" type="button" data-action="add-members" data-id="' +
        escAttr(group.id) +
        '">Add members</button></div></div>'

    view.innerHTML =
      noticesMarkup() +
      '<section class="panel"><div class="panel-head"><div class="panel-title-row">' +
      '<button class="back-btn" type="button" data-action="back-groups" aria-label="Back to groups">' +
      icon('left') +
      '</button><div><h2 class="panel-title">' +
      esc(group.data.name) +
      '</h2><p class="panel-sub">' +
      entries.length +
      ' member' +
      (entries.length === 1 ? '' : 's') +
      (group.data.description ? ' · ' + esc(group.data.description) : '') +
      '</p></div></div><div class="panel-actions">' +
      '<button class="btn btn-secondary btn-sm" type="button" data-action="add-members" data-id="' +
      escAttr(group.id) +
      '">' +
      icon('plus') +
      'Add members</button>' +
      '<button class="btn btn-primary btn-sm" type="button" data-action="message-group" data-id="' +
      escAttr(group.id) +
      '">' +
      icon('message') +
      'Message group</button>' +
      '<button class="icon-btn" type="button" data-action="edit-group" data-id="' +
      escAttr(group.id) +
      '" title="Edit group" aria-label="Edit group">' +
      icon('edit') +
      '</button>' +
      '<button class="icon-btn is-danger" type="button" data-action="delete-group" data-id="' +
      escAttr(group.id) +
      '" title="Delete group" aria-label="Delete group">' +
      icon('trash') +
      '</button></div></div><div class="member-list">' +
      members +
      '</div></section>'
  }

  /* ── Modal helpers ──────────────────────────────────────────────────── */

  function openModal(options) {
    var title = options.title || ''
    var subtitle = options.subtitle || ''
    var body = options.body || ''
    var footer = options.footer || ''
    modalRoot.innerHTML =
      '<div class="modal-backdrop" data-dismiss><section class="modal' +
      (options.wide ? ' is-wide' : '') +
      '" role="dialog" aria-modal="true" aria-label="' +
      escAttr(title) +
      '"><header class="modal-head"><div><h2 class="modal-title">' +
      esc(title) +
      '</h2>' +
      (subtitle ? '<p class="modal-sub">' + esc(subtitle) + '</p>' : '') +
      '</div><button class="modal-close" type="button" data-close aria-label="Close">' +
      icon('x') +
      '</button></header><div class="modal-body">' +
      body +
      '</div>' +
      (footer ? '<footer class="modal-foot">' + footer + '</footer>' : '') +
      '</section></div>'
    document.body.classList.add('modal-open')

    var focusTarget = modalRoot.querySelector(
      '.modal-body input:not([type="checkbox"]):not([type="file"]), .modal-body textarea, .modal-body select',
    )
    if (focusTarget) {
      focusTarget.focus()
    }
  }

  function closeModal(result) {
    modalRoot.innerHTML = ''
    document.body.classList.remove('modal-open')
    pickerRefresh = null
    var resolver = confirmResolver
    confirmResolver = null
    if (resolver) resolver(result === true)
  }

  function askConfirm(options) {
    return new Promise(function (resolve) {
      confirmResolver = resolve
      openModal({
        title: options.title,
        subtitle: options.subtitle,
        body:
          '<div class="banner is-warning">' +
          icon('alert') +
          '<span>' +
          esc(options.message) +
          '</span></div>',
        footer:
          '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
          '<button class="btn ' +
          (options.tone === 'danger' ? 'btn-danger' : 'btn-primary') +
          '" type="button" data-confirm>' +
          esc(options.confirmLabel || 'Confirm') +
          '</button>',
      })
      var confirm = modalRoot.querySelector('[data-confirm]')
      var cancel = modalRoot.querySelector('[data-cancel]')
      if (cancel) {
        cancel.addEventListener('click', function () {
          closeModal()
        })
      }
      if (confirm) {
        confirm.addEventListener('click', function () {
          var finish = confirmResolver
          confirmResolver = null
          closeModal()
          if (finish) finish(true)
        })
      }
    })
  }

  function formError(message) {
    var element = modalRoot.querySelector('.form-error')
    if (!element) return
    element.textContent = message
    element.hidden = !message
  }

  function setBusy(button, busy, label) {
    if (!button) return
    button.disabled = busy
    if (busy) {
      button.dataset.label = button.innerHTML
      button.innerHTML = '<span class="spinner"></span>' + (label || 'Working…')
    } else if (button.dataset.label) {
      button.innerHTML = button.dataset.label
      delete button.dataset.label
    }
  }

  /* ── Contact + group forms ──────────────────────────────────────────── */

  function openContactForm(contact) {
    var data = (contact && contact.data) || {}
    var editing = Boolean(contact)
    openModal({
      title: editing ? 'Edit contact' : 'New contact',
      subtitle: editing ? 'Update this person’s details.' : 'Add someone to this workspace address book.',
      body:
        '<div class="form-error" hidden></div>' +
        '<form id="contact-form" novalidate>' +
        '<div class="field"><label class="label" for="contact-name">Name</label><input class="input" id="contact-name" name="name" maxlength="120" required value="' +
        escAttr(data.name) +
        '" placeholder="Ada Lovelace"></div>' +
        '<div class="form-row">' +
        '<div class="field"><label class="label" for="contact-phone">Phone number</label><input class="input" id="contact-phone" name="phoneNumber" maxlength="32" required value="' +
        escAttr(data.phoneNumber) +
        '" placeholder="+63 917 123 4567" inputmode="tel"></div>' +
        '<div class="field"><label class="label" for="contact-email">Email</label><input class="input" id="contact-email" name="email" type="email" maxlength="254" value="' +
        escAttr(data.email) +
        '" placeholder="ada@example.com"></div>' +
        '</div>' +
        '<div class="field"><label class="label" for="contact-company">Company</label><input class="input" id="contact-company" name="company" maxlength="120" value="' +
        escAttr(data.company) +
        '" placeholder="Analytical Engines Ltd."></div>' +
        '<div class="form-row">' +
        '<div class="field"><label class="label" for="contact-appointment-date">Appointment date</label><input class="input" id="contact-appointment-date" name="appointmentDate" type="date" value="' +
        escAttr(data.appointmentDate) +
        '"></div>' +
        '<div class="field"><label class="label" for="contact-appointment-time">Appointment time</label><input class="input" id="contact-appointment-time" name="appointmentTime" maxlength="40" value="' +
        escAttr(data.appointmentTime) +
        '" placeholder="10:00 AM"></div>' +
        '</div>' +
        '<div class="field"><label class="label" for="contact-doctor">Doctor / provider</label><input class="input" id="contact-doctor" name="doctorName" maxlength="120" value="' +
        escAttr(data.doctorName) +
        '" placeholder="Dr. Maya Santos"></div>' +
        '<div class="field"><label class="label" for="contact-notes">Notes</label><textarea class="textarea" id="contact-notes" name="notes" maxlength="2000" placeholder="Anything useful before you text this person…">' +
        esc(data.notes) +
        '</textarea></div>' +
        '</form>',
      footer:
        '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
        '<button class="btn btn-primary" type="submit" form="contact-form" id="save-contact">' +
        (editing ? 'Save changes' : 'Add contact') +
        '</button>',
    })

    var form = document.getElementById('contact-form')
    var cancel = modalRoot.querySelector('[data-cancel]')
    if (cancel) {
      cancel.addEventListener('click', function () {
        closeModal()
      })
    }
    form.addEventListener('submit', async function (event) {
      event.preventDefault()
      formError('')
      var values = new FormData(form)
      var payload = {
        name: String(values.get('name') || '').trim(),
        phoneNumber: String(values.get('phoneNumber') || '').trim(),
        email: String(values.get('email') || '').trim(),
        company: String(values.get('company') || '').trim(),
        appointmentDate: String(values.get('appointmentDate') || '').trim(),
        appointmentTime: String(values.get('appointmentTime') || '').trim(),
        doctorName: String(values.get('doctorName') || '').trim(),
        notes: String(values.get('notes') || '').trim(),
      }
      if (!payload.name || !payload.phoneNumber) {
        formError('Name and phone number are required.')
        return
      }
      var save = document.getElementById('save-contact')
      setBusy(save, true, 'Saving…')
      try {
        if (editing) {
          await SDK.records.update('contacts', contact.id, payload)
        } else {
          await SDK.records.create('contacts', payload)
        }
        closeModal()
        notify(editing ? 'Contact updated.' : 'Contact added.', 'success')
        await loadData(true)
      } catch (error) {
        formError(friendlyError(error))
        setBusy(save, false)
      }
    })
  }

  function openGroupForm(group) {
    var editing = Boolean(group)
    var data = (group && group.data) || {}
    openModal({
      title: editing ? 'Edit group' : 'New group',
      subtitle: 'Groups make it easy to message several contacts at once.',
      body:
        '<div class="form-error" hidden></div>' +
        '<form id="group-form" novalidate>' +
        '<div class="field"><label class="label" for="group-name">Group name</label><input class="input" id="group-name" name="name" maxlength="80" required value="' +
        escAttr(data.name) +
        '" placeholder="Family, Clients, Deliveries…"></div>' +
        '<div class="field"><label class="label" for="group-description">Description</label><textarea class="textarea" id="group-description" name="description" maxlength="500" placeholder="What is this group for?">' +
        esc(data.description) +
        '</textarea></div></form>',
      footer:
        '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
        '<button class="btn btn-primary" type="submit" form="group-form" id="save-group">' +
        (editing ? 'Save changes' : 'Create group') +
        '</button>',
    })

    var form = document.getElementById('group-form')
    var cancel = modalRoot.querySelector('[data-cancel]')
    if (cancel) {
      cancel.addEventListener('click', function () {
        closeModal()
      })
    }
    form.addEventListener('submit', async function (event) {
      event.preventDefault()
      formError('')
      var values = new FormData(form)
      var payload = {
        name: String(values.get('name') || '').trim(),
        description: String(values.get('description') || '').trim(),
      }
      if (!payload.name) {
        formError('Give the group a name.')
        return
      }
      var save = document.getElementById('save-group')
      setBusy(save, true, 'Saving…')
      try {
        if (editing) {
          await SDK.records.update('groups', group.id, payload)
        } else {
          await SDK.records.create('groups', payload)
        }
        closeModal()
        notify(editing ? 'Group updated.' : 'Group created.', 'success')
        await loadData(true)
      } catch (error) {
        formError(friendlyError(error))
        setBusy(save, false)
      }
    })
  }

  async function deleteContact(contact) {
    var ok = await askConfirm({
      title: 'Delete contact?',
      message:
        nameOf(contact) +
        ' will be removed from the address book and from every group. This cannot be undone.',
      confirmLabel: 'Delete contact',
      tone: 'danger',
    })
    if (!ok) return
    try {
      var membershipIds = state.memberships
        .filter(function (membership) {
          return membership.data.contactId === contact.id
        })
        .map(function (membership) {
          return membership.id
        })
      if (membershipIds.length) {
        await removeManyRecords('memberships', membershipIds)
      }
      await SDK.records.remove('contacts', contact.id)
      state.selected.delete(contact.id)
      notify('Contact deleted.', 'success')
      await loadData(true)
    } catch (error) {
      notify(friendlyError(error), 'error')
    }
  }

  async function deleteGroup(group) {
    var ok = await askConfirm({
      title: 'Delete group?',
      message:
        'The group “' +
        group.data.name +
        '” will be deleted. Contacts stay in your address book.',
      confirmLabel: 'Delete group',
      tone: 'danger',
    })
    if (!ok) return
    try {
      var membershipIds = state.memberships
        .filter(function (membership) {
          return membership.data.groupId === group.id
        })
        .map(function (membership) {
          return membership.id
        })
      if (membershipIds.length) {
        await removeManyRecords('memberships', membershipIds)
      }
      await SDK.records.remove('groups', group.id)
      if (state.activeGroupId === group.id) state.activeGroupId = null
      notify('Group deleted.', 'success')
      await loadData(true)
    } catch (error) {
      notify(friendlyError(error), 'error')
    }
  }

  async function removeMember(membership) {
    var contact = getContact(membership.data.contactId)
    var group = getGroup(membership.data.groupId)
    if (!contact || !group) return
    var ok = await askConfirm({
      title: 'Remove from group?',
      message:
        nameOf(contact) + ' will be removed from “' + group.data.name + '”. The contact stays in your address book.',
      confirmLabel: 'Remove member',
    })
    if (!ok) return
    try {
      await SDK.records.remove('memberships', membership.id)
      notify('Member removed.', 'success')
      await loadData(true)
    } catch (error) {
      notify(friendlyError(error), 'error')
    }
  }

  /* ── Group membership pickers ───────────────────────────────────────── */

  function openAddMembers(group) {
    var existing = memberIds(group.id)
    var available = state.contacts.filter(function (contact) {
      return !existing.has(contact.id)
    })
    if (!available.length) {
      notify('Every contact is already in this group.', 'error')
      return
    }

    var selected = new Set()
    var query = ''

    openModal({
      title: 'Add members',
      subtitle: 'Choose contacts to add to “' + group.data.name + '”.',
      body:
        '<label class="search">' +
        icon('search') +
        '<span class="sr-only">Search contacts</span>' +
        '<input id="member-search" type="search" placeholder="Search contacts"></label>' +
        '<div class="picker" id="member-picker"></div>',
      footer:
        '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
        '<button class="btn btn-primary" type="button" id="add-members-confirm" disabled>Add members</button>',
    })

    var picker = document.getElementById('member-picker')
    var confirm = document.getElementById('add-members-confirm')
    var search = document.getElementById('member-search')
    var cancel = modalRoot.querySelector('[data-cancel]')

    function visibleAvailable() {
      var term = query.trim().toLowerCase()
      return available
        .slice()
        .sort(byName)
        .filter(function (contact) {
          if (!term) return true
          return [nameOf(contact), phoneOf(contact), emailOf(contact)]
            .join(' ')
            .toLowerCase()
            .indexOf(term) !== -1
        })
    }

    function syncConfirm() {
      confirm.disabled = selected.size === 0
      confirm.textContent =
        selected.size === 0
          ? 'Add members'
          : 'Add ' + selected.size + ' member' + (selected.size === 1 ? '' : 's')
    }

    function renderPicker() {
      var list = visibleAvailable()
      picker.innerHTML = list.length
        ? list
            .map(function (contact) {
              return (
                '<label class="picker-row"><input type="checkbox" data-picker-id="' +
                escAttr(contact.id) +
                '"' +
                (selected.has(contact.id) ? ' checked' : '') +
                '>' +
                avatar(contact) +
                '<span class="person-copy"><span class="person-name">' +
                esc(nameOf(contact)) +
                '</span><span class="person-meta">' +
                esc(phoneOf(contact) || 'No number') +
                '</span></span></label>'
              )
            })
            .join('')
        : '<div class="empty" style="padding: 22px"><p>No matching contacts.</p></div>'
      syncConfirm()
    }

    picker.addEventListener('change', function (event) {
      var input = event.target.closest('[data-picker-id]')
      if (!input) return
      if (input.checked) selected.add(input.dataset.pickerId)
      else selected.delete(input.dataset.pickerId)
      syncConfirm()
    })
    search.addEventListener('input', function () {
      query = search.value
      renderPicker()
    })
    cancel.addEventListener('click', function () {
      closeModal()
    })
    confirm.addEventListener('click', async function () {
      if (!selected.size) return
      setBusy(confirm, true, 'Adding…')
      try {
        var items = Array.from(selected).map(function (contactId) {
          return { groupId: group.id, contactId: contactId }
        })
        await createManyRecords('memberships', items)
        closeModal()
        notify(
          items.length + ' member' + (items.length === 1 ? '' : 's') + ' added.',
          'success',
        )
        await loadData(true)
      } catch (error) {
        setBusy(confirm, false)
        notify(friendlyError(error), 'error')
      }
    })

    renderPicker()
  }

  function openBulkAddToGroup() {
    if (!state.selected.size) return
    if (!state.groups.length) {
      notify('Create a group first.', 'error')
      return
    }
    var selectedContacts = state.contacts.filter(function (contact) {
      return state.selected.has(contact.id)
    })
    var options = state.groups
      .slice()
      .sort(function (a, b) {
        return String(a.data.name || '').localeCompare(String(b.data.name || ''))
      })
      .map(function (group) {
        return '<option value="' + escAttr(group.id) + '">' + esc(group.data.name) + '</option>'
      })
      .join('')

    openModal({
      title: 'Add to group',
      subtitle: selectedContacts.length + ' contact' + (selectedContacts.length === 1 ? '' : 's') + ' selected.',
      body:
        '<div class="form-error" hidden></div>' +
        '<div class="field"><label class="label" for="bulk-group">Group</label><select class="select" id="bulk-group">' +
        options +
        '</select></div><p class="help">Contacts already in the group are skipped.</p>',
      footer:
        '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
        '<button class="btn btn-primary" type="button" id="bulk-add-confirm">Add to group</button>',
    })

    var cancel = modalRoot.querySelector('[data-cancel]')
    var confirm = document.getElementById('bulk-add-confirm')
    cancel.addEventListener('click', function () {
      closeModal()
    })
    confirm.addEventListener('click', async function () {
      var groupId = document.getElementById('bulk-group').value
      var group = getGroup(groupId)
      if (!group) return
      var existing = memberIds(groupId)
      var items = selectedContacts
        .filter(function (contact) {
          return !existing.has(contact.id)
        })
        .map(function (contact) {
          return { groupId: groupId, contactId: contact.id }
        })
      if (!items.length) {
        formError('Those contacts are already in this group.')
        return
      }
      setBusy(confirm, true, 'Adding…')
      try {
        await createManyRecords('memberships', items)
        closeModal()
        state.selected.clear()
        notify(items.length + ' contact' + (items.length === 1 ? '' : 's') + ' added to ' + group.data.name + '.', 'success')
        await loadData(true)
      } catch (error) {
        formError(friendlyError(error))
        setBusy(confirm, false)
      }
    })
  }

  /* ── Messaging ──────────────────────────────────────────────────────── */

  async function openMessage(contacts, title) {
    var seen = new Set()
    var recipients = []
    contacts.forEach(function (contact) {
      var phone = phoneOf(contact)
      var key = phoneKey(phone)
      if (!key || seen.has(key)) return
      seen.add(key)
      recipients.push({ contact: contact, phone: phone })
    })
    if (!recipients.length) {
      notify('No phone numbers to message.', 'error')
      return
    }
    if (recipients.length > 100) {
      notify('Message 100 contacts or fewer at a time.', 'error')
      return
    }

    state.deviceError = ''
    try {
      state.devices = await SDK.devices.list()
    } catch (error) {
      if (state.devices === null) state.devices = []
      state.deviceError = friendlyError(error)
    }

    var deviceOptions =
      '<option value="">Any gateway</option>' +
      (state.devices || [])
        .map(function (device) {
          return (
            '<option value="' +
            escAttr(device.id) +
            '">' +
            esc(device.name) +
            (device.active ? ' · online' : ' · idle') +
            '</option>'
          )
        })
        .join('')

    openModal({
      title: title,
      subtitle:
        recipients.length +
        ' recipient' +
        (recipients.length === 1 ? '' : 's') +
        '. Messages are queued for your Android gateway.',
      wide: true,
      body:
        '<div class="form-error" hidden></div>' +
        '<div class="recipients">' +
        recipients
          .map(function (recipient) {
            return (
              '<span class="recipient"><strong>' +
              esc(nameOf(recipient.contact)) +
              '</strong>' +
              esc(recipient.phone) +
              '</span>'
            )
          })
          .join('') +
        '</div>' +
        '<div class="form-row">' +
        '<div class="field"><label class="label" for="message-device">Send from</label><select class="select" id="message-device">' +
        deviceOptions +
        '</select></div>' +
        '<div class="field"><label class="label" for="message-body">Message</label><textarea class="textarea" id="message-body" maxlength="4096" rows="4" placeholder="Write your message…"></textarea>' +
        '<div class="chips" style="margin-top: 8px">' +
        [
          'client_name',
          'client_phone',
          'clinic_name',
          'appointment_date',
          'appointment_time',
          'doctor_name',
        ]
          .map(function (variable) {
            return (
              '<button type="button" class="chip" data-variable="{{ ' +
              variable +
              ' }}">' +
              variable +
              '</button>'
            )
          })
          .join('') +
        '</div>' +
        '<p class="help"><span id="message-count">0</span> characters · <span id="message-segments">1</span> SMS</p></div>' +
        '</div>' +
        (state.deviceError
          ? '<div class="banner is-warning">' +
            icon('alert') +
            '<span>Could not load gateways: ' +
            esc(state.deviceError) +
            '</span></div>'
          : '') +
        ((state.devices || []).length === 0
          ? '<div class="banner is-warning">' +
            icon('device') +
            '<span>No paired gateway is listed. Messages stay queued until a phone connects.</span></div>'
          : ''),
      footer:
        '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
        '<button class="btn btn-primary" type="button" id="send-message">Queue message</button>',
    })

    var body = document.getElementById('message-body')
    var count = document.getElementById('message-count')
    var segments = document.getElementById('message-segments')
    var send = document.getElementById('send-message')
    var cancel = modalRoot.querySelector('[data-cancel]')
    var device = document.getElementById('message-device')

    body.addEventListener('input', function () {
      count.textContent = String(body.value.length)
      segments.textContent = String(Math.max(1, Math.ceil(body.value.length / 160)))
    })
    modalRoot.querySelectorAll('[data-variable]').forEach(function (button) {
      button.addEventListener('click', function () {
        var token = button.getAttribute('data-variable') || ''
        var start = body.selectionStart ?? body.value.length
        var end = body.selectionEnd ?? start
        body.value = body.value.slice(0, start) + token + body.value.slice(end)
        body.focus()
        var cursor = start + token.length
        body.setSelectionRange(cursor, cursor)
        body.dispatchEvent(new Event('input'))
      })
    })
    cancel.addEventListener('click', function () {
      closeModal()
    })

    send.addEventListener('click', async function () {
      var text = body.value.trim()
      if (!text) {
        formError('Write a message first.')
        return
      }
      formError('')
      var deviceId = device.value
      var queued = 0
      var failures = []
      setBusy(send, true, 'Queueing…')
      for (var index = 0; index < recipients.length; index += 1) {
        var recipient = recipients[index]
        send.innerHTML =
          '<span class="spinner"></span>Queueing ' +
          (index + 1) +
          ' of ' +
          recipients.length +
          '…'
        try {
          await SDK.messages.send({
            to: recipient.phone,
            body: text,
            deviceId: deviceId || undefined,
            clientMessageId: makeClientId(index),
          })
          queued += 1
        } catch (error) {
          failures.push(nameOf(recipient.contact) + ': ' + friendlyError(error))
          if (error && error.status === 429) break
        }
      }

      if (!failures.length) {
        closeModal()
        notify(
          'Queued ' + queued + ' message' + (queued === 1 ? '' : 's') + '.',
          'success',
        )
        return
      }

      openModal({
        title: queued ? 'Some messages were queued' : 'Could not queue messages',
        subtitle: queued + ' queued · ' + failures.length + ' failed',
        body:
          '<div class="banner is-warning">' +
          icon('alert') +
          '<span>Some recipients were not queued. Messages that were queued stay queued; send again only to the recipients that failed.</span></div>' +
          '<div class="picker">' +
          failures
            .map(function (failure) {
              return '<div class="picker-row">' + esc(failure) + '</div>'
            })
            .join('') +
          '</div>',
        footer: '<button class="btn btn-primary" type="button" data-close>Close</button>',
      })
    })
  }

  function messageContact(contact) {
    var phone = phoneOf(contact)
    if (!phone) {
      notify('Add a phone number first.', 'error')
      return
    }
    SDK.ui.openMessages({ to: phone }).catch(function (error) {
      notify(friendlyError(error), 'error')
    })
  }

  function messageGroup(group) {
    var entries = groupMemberEntries(group.id)
    var contacts = entries.map(function (entry) {
      return entry.contact
    })
    if (!contacts.length) {
      notify('Add members to this group first.', 'error')
      return
    }
    openMessage(contacts, 'Message ' + group.data.name)
  }

  function messageSelected() {
    var contacts = state.contacts.filter(function (contact) {
      return state.selected.has(contact.id)
    })
    if (!contacts.length) {
      notify('Select at least one contact.', 'error')
      return
    }
    openMessage(contacts, 'Message selected contacts')
  }

  /* ── CSV import and export ──────────────────────────────────────────── */

  function parseCsv(text) {
    var rows = []
    var row = []
    var field = ''
    var quoted = false
    for (var index = 0; index < text.length; index += 1) {
      var character = text[index]
      if (quoted) {
        if (character === '"') {
          if (text[index + 1] === '"') {
            field += '"'
            index += 1
          } else {
            quoted = false
          }
        } else {
          field += character
        }
        continue
      }
      if (character === '"') {
        quoted = true
      } else if (character === ',') {
        row.push(field)
        field = ''
      } else if (character === '\n') {
        row.push(field)
        rows.push(row)
        row = []
        field = ''
      } else if (character !== '\r') {
        field += character
      }
    }
    if (field.length || row.length) {
      row.push(field)
      rows.push(row)
    }
    return rows.filter(function (item) {
      return item.some(function (value) {
        return String(value).trim()
      })
    })
  }

  function normalizeHeader(value) {
    return String(value || '')
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '')
  }

  function headerIndex(headers, aliases) {
    for (var index = 0; index < headers.length; index += 1) {
      if (aliases.indexOf(headers[index]) !== -1) return index
    }
    return -1
  }

  function openImport() {
    openModal({
      title: 'Import contacts',
      subtitle: 'Upload a CSV with one contact per row.',
      body:
        '<p class="form-note">Columns are matched by name. Supported headers: <strong>name</strong>, <strong>phone</strong>, <strong>email</strong>, <strong>company</strong>, <strong>appointment_date</strong>, <strong>appointment_time</strong>, <strong>doctor_name</strong>, <strong>notes</strong>. If headers are missing, the first two columns are treated as name and phone.</p>' +
        '<div class="field"><label class="label" for="csv-file">CSV file</label><input class="input" id="csv-file" type="file" accept=".csv,text/csv"></div>' +
        '<div class="form-error" hidden></div>' +
        '<div id="csv-preview"></div>',
      footer:
        '<button class="btn btn-secondary" type="button" data-cancel>Cancel</button>' +
        '<button class="btn btn-primary" type="button" id="import-contacts" disabled>Import contacts</button>',
    })

    var input = document.getElementById('csv-file')
    var importButton = document.getElementById('import-contacts')
    var preview = document.getElementById('csv-preview')
    var cancel = modalRoot.querySelector('[data-cancel]')
    var importRows = []
    var importSummary = ''

    cancel.addEventListener('click', function () {
      closeModal()
    })

    input.addEventListener('change', async function () {
      formError('')
      importRows = []
      importSummary = ''
      importButton.disabled = true
      preview.innerHTML = ''
      var file = input.files && input.files[0]
      if (!file) return

      var text = await file.text()
      var rows = parseCsv(text)
      if (!rows.length) {
        preview.innerHTML = '<div class="banner is-error">The file is empty.</div>'
        return
      }

      var headers = rows[0].map(normalizeHeader)
      var indexes = {
        name: headerIndex(headers, ['name', 'fullname', 'contact', 'contactname']),
        phoneNumber: headerIndex(headers, [
          'phone',
          'phonenumber',
          'mobile',
          'mobilenumber',
          'number',
          'tel',
          'telephone',
        ]),
        email: headerIndex(headers, ['email', 'emailaddress']),
        company: headerIndex(headers, ['company', 'organization', 'organisation', 'org']),
        appointmentDate: headerIndex(headers, ['appointmentdate', 'apptdate', 'date']),
        appointmentTime: headerIndex(headers, ['appointmenttime', 'appttime', 'time']),
        doctorName: headerIndex(headers, ['doctorname', 'doctor', 'provider']),
        notes: headerIndex(headers, ['notes', 'note', 'remarks', 'comments']),
      }
      var firstDataRow = 1
      if (indexes.name === -1 && indexes.phoneNumber === -1) {
        indexes.name = 0
        indexes.phoneNumber = rows[0].length > 1 ? 1 : -1
        firstDataRow = 0
      }

      var existing = new Set(
        state.contacts
          .map(function (contact) {
            return phoneKey(phoneOf(contact))
          })
          .filter(Boolean),
      )
      var seen = new Set()
      var skipped = 0
      for (var rowIndex = firstDataRow; rowIndex < rows.length; rowIndex += 1) {
        var row = rows[rowIndex]
        var get = function (key) {
          return indexes[key] === -1 ? '' : String(row[indexes[key]] || '').trim()
        }
        var name = get('name')
        var phone = get('phoneNumber')
        if (!name || !phone) {
          skipped += 1
          continue
        }
        var key = phoneKey(phone)
        if (!key || key.length < 7 || key.length > 15 || existing.has(key) || seen.has(key)) {
          skipped += 1
          continue
        }
        seen.add(key)
        importRows.push({
          name: name,
          phoneNumber: phone,
          email: get('email'),
          company: get('company'),
          appointmentDate: get('appointmentDate'),
          appointmentTime: get('appointmentTime'),
          doctorName: get('doctorName'),
          notes: get('notes'),
        })
      }

      importSummary =
        importRows.length + ' ready · ' + skipped + ' skipped (duplicate or incomplete)'
      preview.innerHTML =
        '<div class="banner ' +
        (importRows.length ? 'is-success' : 'is-warning') +
        '">' +
        icon(importRows.length ? 'check' : 'alert') +
        '<span>' +
        esc(importSummary) +
        '</span></div>' +
        (importRows.length
          ? '<div class="picker">' +
            importRows
              .slice(0, 5)
              .map(function (contact) {
                return (
                  '<div class="picker-row"><strong>' +
                  esc(contact.name) +
                  '</strong><span class="muted">' +
                  esc(contact.phoneNumber) +
                  '</span></div>'
                )
              })
              .join('') +
            (importRows.length > 5
              ? '<div class="picker-row muted">+' + (importRows.length - 5) + ' more</div>'
              : '') +
            '</div>'
          : '')
      importButton.disabled = importRows.length === 0
    })

    importButton.addEventListener('click', async function () {
      if (!importRows.length) return
      setBusy(importButton, true, 'Importing…')
      try {
        var imported = 0
        for (var start = 0; start < importRows.length; start += 200) {
          var chunk = importRows.slice(start, start + 200)
          await SDK.records.createMany('contacts', chunk)
          imported += chunk.length
          importButton.innerHTML =
            '<span class="spinner"></span>Importing ' + imported + ' of ' + importRows.length + '…'
        }
        closeModal()
        state.notice = 'Imported ' + imported + ' contact' + (imported === 1 ? '' : 's') + '.'
        notify(state.notice, 'success')
        await loadData(true)
      } catch (error) {
        formError(friendlyError(error))
        setBusy(importButton, false)
      }
    })
  }

  function csvCell(value) {
    var text = String(value === null || value === undefined ? '' : value)
    return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text
  }

  async function exportCsv() {
    var rows = [
      [
        'name',
        'phoneNumber',
        'email',
        'company',
        'appointment_date',
        'appointment_time',
        'doctor_name',
        'notes',
        'groups',
      ],
    ]
    state.contacts
      .slice()
      .sort(byName)
      .forEach(function (contact) {
        rows.push([
          nameOf(contact),
          phoneOf(contact),
          emailOf(contact),
          companyOf(contact),
          (contact.data && contact.data.appointmentDate) || '',
          (contact.data && contact.data.appointmentTime) || '',
          (contact.data && contact.data.doctorName) || '',
          (contact.data && contact.data.notes) || '',
          contactGroups(contact.id)
            .map(function (group) {
              return group.data.name
            })
            .join('; '),
        ])
      })
    var csv = rows
      .map(function (row) {
        return row.map(csvCell).join(',')
      })
      .join('\r\n')
    try {
      await SDK.ui.download({
        filename: 'txtflow-contacts.csv',
        content: csv,
        mimeType: 'text/csv;charset=utf-8',
      })
      notify('Contacts exported.', 'success')
    } catch (error) {
      notify(friendlyError(error), 'error')
    }
  }

  /* ── Events ─────────────────────────────────────────────────────────── */

  function switchTab(tab) {
    if (tab !== 'contacts' && tab !== 'groups') return
    if (state.tab === tab && !state.activeGroupId) return
    state.tab = tab
    state.activeGroupId = null
    state.query = ''
    state.selected.clear()
    state.notice = ''
    render()
    SDK.ui.navigate(tab).catch(function () {})
  }

  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      switchTab(tab.dataset.tab)
    })
  })

  function onAction(event) {
    var element = event.target.closest('[data-action]')
    if (!element) return
    event.preventDefault()
    var action = element.dataset.action
    var id = element.dataset.id
    switch (action) {
      case 'new-contact':
        openContactForm(null)
        break
      case 'edit-contact':
        openContactForm(getContact(id))
        break
      case 'delete-contact': {
        var contact = getContact(id)
        if (contact) deleteContact(contact)
        break
      }
      case 'message-contact': {
        var messageTarget = getContact(id)
        if (messageTarget) messageContact(messageTarget)
        break
      }
      case 'clear-search':
        state.query = ''
        renderContacts()
        break
      case 'clear-selection':
        state.selected.clear()
        renderContactResults()
        break
      case 'bulk-message':
        messageSelected()
        break
      case 'bulk-add-group':
        openBulkAddToGroup()
        break
      case 'import-csv':
        openImport()
        break
      case 'export-csv':
        exportCsv()
        break
      case 'retry-load':
        loadData()
        break
      case 'new-group':
        openGroupForm(null)
        break
      case 'open-group':
        state.activeGroupId = id
        render()
        break
      case 'back-groups':
        state.activeGroupId = null
        render()
        break
      case 'edit-group': {
        var group = getGroup(id)
        if (group) openGroupForm(group)
        break
      }
      case 'delete-group': {
        var deleteTarget = getGroup(id)
        if (deleteTarget) deleteGroup(deleteTarget)
        break
      }
      case 'message-group': {
        var messageGroupTarget = getGroup(id)
        if (messageGroupTarget) messageGroup(messageGroupTarget)
        break
      }
      case 'add-members': {
        var addTarget = getGroup(id)
        if (addTarget) openAddMembers(addTarget)
        break
      }
      case 'remove-member': {
        var membership = state.memberships.find(function (item) {
          return item.id === id
        })
        if (membership) removeMember(membership)
        break
      }
      default:
        break
    }
  }

  headActions.addEventListener('click', onAction)
  view.addEventListener('click', onAction)

  view.addEventListener('change', function (event) {
    var target = event.target
    if (target.matches('[data-select-contact]')) {
      if (target.checked) state.selected.add(target.dataset.selectContact)
      else state.selected.delete(target.dataset.selectContact)
      renderContactResults()
      return
    }
    if (target.id === 'select-all-contacts') {
      filteredContacts().forEach(function (contact) {
        if (target.checked) state.selected.add(contact.id)
        else state.selected.delete(contact.id)
      })
      renderContactResults()
    }
  })

  view.addEventListener('input', function (event) {
    if (event.target.id === 'contact-search') {
      state.query = event.target.value
      renderContactResults()
    }
  })

  modalRoot.addEventListener('click', function (event) {
    if (event.target.hasAttribute('data-dismiss')) {
      closeModal()
      return
    }
    if (event.target.closest('[data-close]')) {
      closeModal()
    }
  })

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && document.body.classList.contains('modal-open')) {
      closeModal()
    }
  })

  /* ── Bootstrap ──────────────────────────────────────────────────────── */

  SDK.ready.then(function (payload) {
    var navigation = (payload.plugin && payload.plugin.navigation) || []
    var page =
      payload.page ||
      (navigation[0] && navigation[0].page) ||
      'contacts'
    state.tab = page === 'groups' ? 'groups' : 'contacts'
    document.title =
      (payload.plugin && payload.plugin.name ? payload.plugin.name + ' · ' : '') + 'TxtFlow'
    loadData()
  })

  SDK.on('navigate', function (page) {
    var tab = page === 'groups' ? 'groups' : 'contacts'
    if (state.tab === tab) return
    state.tab = tab
    state.activeGroupId = null
    state.query = ''
    state.selected.clear()
    state.notice = ''
    render()
  })
})()
