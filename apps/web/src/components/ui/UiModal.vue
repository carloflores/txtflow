<script setup lang="ts">
import { X } from '@lucide/vue'

defineProps<{
  open: boolean
  title: string
  subtitle?: string
}>()

defineEmits<{
  close: []
}>()
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="ui-modal-backdrop" @click.self="$emit('close')">
      <section class="ui-modal" role="dialog" aria-modal="true" :aria-label="title">
        <header class="ui-modal-header">
          <div>
            <h2 class="ui-modal-title">{{ title }}</h2>
            <p v-if="subtitle" class="ui-modal-subtitle">{{ subtitle }}</p>
          </div>
          <button class="ui-modal-close" type="button" aria-label="Close" @click="$emit('close')">
            <X :size="18" />
          </button>
        </header>
        <div class="ui-modal-body">
          <slot />
        </div>
        <div v-if="$slots.actions" class="ui-modal-actions">
          <slot name="actions" />
        </div>
      </section>
    </div>
  </Teleport>
</template>
