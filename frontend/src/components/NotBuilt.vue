<script setup lang="ts">
import { useI18n } from 'vue-i18n'

defineProps<{ title: string; task: string }>()
const { t } = useI18n()
</script>

<template>
  <section>
    <h1 class="text-2xl font-semibold text-brand-ink">{{ title }}</h1>
    <p class="mt-3 rounded-md border border-dashed border-muted/40 bg-white p-4 text-muted">
      {{ t('placeholder.notBuilt', { task }) }}
    </p>
  </section>
</template>
