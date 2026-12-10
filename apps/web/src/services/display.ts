export function formatDate(value: string | null) {
  if (!value) {
    return 'No data yet'
  }

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

export function formatRelative(value: string | null) {
  if (!value) {
    return 'Never'
  }

  const diffMs = Date.now() - new Date(value).getTime()
  const diffMinutes = Math.round(diffMs / 60000)

  if (diffMinutes < 1) {
    return 'Just now'
  }
  if (diffMinutes < 60) {
    return `${diffMinutes}m ago`
  }

  const diffHours = Math.round(diffMinutes / 60)
  if (diffHours < 24) {
    return `${diffHours}h ago`
  }

  return `${Math.round(diffHours / 24)}d ago`
}

export function truncate(value: string, length = 100) {
  return value.length <= length ? value : `${value.slice(0, length)}...`
}

export function statusClass(status: string) {
  const normalized = status.toLowerCase()
  if (['delivered', 'sent', 'received', 'paired', 'active'].includes(normalized)) {
    return 'is-success'
  }
  if (['failed', 'expired', 'error'].includes(normalized)) {
    return 'is-danger'
  }
  if (['queued', 'fetched', 'pending'].includes(normalized)) {
    return 'is-warning'
  }
  return 'is-muted'
}

export function titleCase(value: string) {
  return value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}
