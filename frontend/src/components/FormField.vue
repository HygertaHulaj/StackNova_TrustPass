<script setup lang="ts">
/** Label + control slot + one message line. The control must use id=`${id}` and aria-describedby=`${id}-msg`. */
defineProps<{ id: string; label: string; hint?: string; error?: string }>()
</script>

<template>
  <div>
    <label :for="id" class="tp-label">{{ label }}</label>
    <slot />
    <p v-if="error" :id="`${id}-msg`" class="tp-error">{{ error }}</p>
    <p v-else-if="hint" :id="`${id}-msg`" class="tp-hint">{{ hint }}</p>
  </div>
</template>
