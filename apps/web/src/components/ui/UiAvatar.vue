<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    name?: string | null
    light?: boolean
    large?: boolean
  }>(),
  {
    name: 'TxtFlow',
    light: false,
    large: false,
  },
)

const initials = computed(() => {
  const value = (props.name || 'T').trim()
  if (!value) return 'T'
  const parts = value.split(/\s+/).filter(Boolean)
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase()
})
</script>

<template>
  <span
    :class="['ui-avatar', light && 'ui-avatar--light', large && 'ui-avatar--lg']"
    :aria-label="name || 'TxtFlow'"
  >
    {{ initials }}
  </span>
</template>
