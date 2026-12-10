<script setup lang="ts">
defineProps<{
  title: string
  text?: string
}>()
</script>

<template>
  <div class="ui-empty">
    <div class="ui-empty-icon">
      <slot name="icon" />
    </div>
    <h3 class="ui-empty-title">{{ title }}</h3>
    <p v-if="text" class="ui-empty-text">{{ text }}</p>
    <div v-if="$slots.actions" class="ui-empty-actions">
      <slot name="actions" />
    </div>
  </div>
</template>
