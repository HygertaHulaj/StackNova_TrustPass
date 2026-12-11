<script setup lang="ts">
/** Status pill with an icon character, so the state never depends on colour alone (WCAG 1.4.1). */
import type { Tone } from './tone'
defineProps<{ tone: Tone; label: string }>()
const TONES: Record<Tone, { cls: string; icon: string }> = {
  ok: { cls: 'bg-accent-strong/10 text-accent-strong', icon: '✓' },
  bad: { cls: 'bg-danger/10 text-danger', icon: '✕' },
  warn: { cls: 'bg-warning/10 text-warning', icon: '!' },
  muted: { cls: 'bg-surface text-muted ring-1 ring-brand/10', icon: '–' },
  info: { cls: 'bg-brand/10 text-brand', icon: '•' },
}
</script>

<template>
  <span class="inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium" :class="TONES[tone].cls">
    <span aria-hidden="true">{{ TONES[tone].icon }}</span>{{ label }}
  </span>
</template>
