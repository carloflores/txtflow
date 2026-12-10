<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{
    label: string
    value: string | number
    hint?: string
    icon?: Component
    tone?: 'blue' | 'green' | 'amber' | 'red' | 'violet'
  }>(),
  {
    tone: 'blue',
  },
)
</script>

<template>
  <article class="ui-stat">
    <div>
      <p class="ui-stat-label">{{ label }}</p>
      <p class="ui-stat-value">{{ value }}</p>
      <p v-if="hint" class="ui-stat-hint">{{ hint }}</p>
    </div>
    <div v-if="icon" :class="['ui-stat-icon', tone !== 'blue' && `is-${tone}`]">
      <component :is="icon" :size="19" :stroke-width="1.9" />
    </div>
  </article>
</template>
