<script setup lang="ts">
/** Same title, intro and action placement on every app page. */
defineProps<{ title: string; intro?: string }>()
</script>

<template>
  <div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
    <div class="min-w-0">
      <h1 class="text-2xl font-semibold text-brand-ink">{{ title }}</h1>
      <p v-if="intro" class="mt-1 max-w-3xl text-muted">{{ intro }}</p>
      <slot name="intro" />
    </div>
    <div v-if="$slots.actions" class="flex shrink-0 flex-wrap gap-2"><slot name="actions" /></div>
  </div>
</template>
