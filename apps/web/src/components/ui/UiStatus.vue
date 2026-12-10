<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
  label?: string
}>()

const variants: Record<string, { tone: string; label: string }> = {
  delivered: { tone: 'success', label: 'Delivered' },
  sent: { tone: 'info', label: 'Sent' },
  received: { tone: 'violet', label: 'Received' },
  queued: { tone: 'warning', label: 'Queued' },
  fetched: { tone: 'warning', label: 'Sending' },
  pending: { tone: 'warning', label: 'Pending' },
  scheduled: { tone: 'info', label: 'Scheduled' },
  failed: { tone: 'danger', label: 'Failed' },
  error: { tone: 'danger', label: 'Error' },
  active: { tone: 'success', label: 'Active' },
  online: { tone: 'success', label: 'Online' },
  paired: { tone: 'success', label: 'Paired' },
  offline: { tone: 'neutral', label: 'Offline' },
  idle: { tone: 'neutral', label: 'Idle' },
  expired: { tone: 'danger', label: 'Expired' },
  revoked: { tone: 'neutral', label: 'Revoked' },
}

const resolved = computed(() => {
  const key = props.status.toLowerCase()
  return variants[key] ?? {
    tone: 'neutral',
    label: key.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase()),
  }
})
</script>

<template>
  <span :class="['ui-chip', `ui-chip--${resolved.tone}`]">
    <span class="ui-chip-dot" aria-hidden="true" />
    {{ label || resolved.label }}
  </span>
</template>
