<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { getReadiness } from '@/services/api'

const { t } = useI18n()
// Real readiness of Registry + chain from the backend; never a hardcoded "online" badge.
const ready = useQuery({ queryKey: ['health', 'ready'], queryFn: getReadiness, refetchInterval: 15_000 })
const label = computed(() => {
  if (ready.isPending.value) return t('status.checking')
  if (ready.isError.value) return t('status.error')
  return ready.data.value?.status === 'ready' ? t('status.ready') : t('status.degraded')
})
const tone = computed(() =>
  ready.data.value?.status === 'ready' ? 'bg-accent-strong' : ready.isPending.value ? 'bg-muted' : 'bg-danger',
)
</script>

<template>
  <section class="max-w-2xl">
    <h1 class="text-3xl font-semibold leading-tight text-brand-ink">{{ t('home.title') }}</h1>
    <p class="mt-4 text-lg text-muted">{{ t('home.body') }}</p>
    <div class="mt-8 rounded-lg border border-brand/10 bg-white p-4" aria-live="polite">
      <h2 class="text-sm font-semibold uppercase tracking-wide text-muted">{{ t('home.status') }}</h2>
      <p class="mt-2 flex items-center gap-2">
        <span class="inline-block h-2.5 w-2.5 rounded-full" :class="tone" aria-hidden="true" />
        <span>{{ label }}</span>
      </p>
      <ul v-if="ready.data.value" class="mt-2 text-sm text-muted">
        <li v-for="d in ready.data.value.dependencies" :key="d.name" :title="d.detail">
          {{ $te(`home.deps.${d.name}`) ? t(`home.deps.${d.name}`) : d.name }}: {{ d.ok ? t('home.depOk') : t('home.depDown') }}
        </li>
      </ul>
    </div>
  </section>
</template>
