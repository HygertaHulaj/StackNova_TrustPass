<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const summary = useQuery({ queryKey: computed(() => ['dashboard', auth.organizationId]), queryFn: api.dashboard })
const cards = computed(() => {
  const s = summary.data.value
  return s
    ? [
        { key: 'total', value: s.totalProducts },
        { key: 'drafts', value: s.draftProducts },
        { key: 'ready', value: s.draftsReadyToPublish },
        { key: 'archived', value: s.archivedProducts },
      ]
    : []
})
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.dashboard') }}</h1>
      <RouterLink v-if="auth.canWrite" :to="{ name: 'product-new' }" class="tp-btn-primary">{{ t('products.new') }}</RouterLink>
    </div>
    <p v-if="summary.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <div v-else-if="summary.isError.value" class="mt-6 rounded-md bg-danger/10 p-4 text-danger" role="alert">
      {{ t('common.loadFailed') }}
      <button type="button" class="ml-2 underline" @click="summary.refetch()">{{ t('common.retry') }}</button>
    </div>
    <dl v-else class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <div v-for="c in cards" :key="c.key" class="tp-card">
        <dt class="text-sm text-muted">{{ t(`dashboard.${c.key}`) }}</dt>
        <dd class="mt-1 text-3xl font-semibold text-brand-ink">{{ c.value }}</dd>
      </div>
    </dl>
    <p v-if="summary.data.value && summary.data.value.totalProducts === 0" class="tp-card mt-6 text-muted">
      {{ t('dashboard.empty') }}
    </p>
    <p class="mt-6 text-sm text-muted">{{ t('dashboard.publishLater') }}</p>
  </section>
</template>
