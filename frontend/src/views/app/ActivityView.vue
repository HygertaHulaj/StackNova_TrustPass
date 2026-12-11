<script setup lang="ts">
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/components/ui/PageHeader.vue'
import Pagination from '@/components/ui/Pagination.vue'
import { useDates } from '@/features/dates'
import { shortHash } from '@/features/passport/display'
import { api, ApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, te } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const page = ref(1)
const pageSize = ref(25)
const log = useQuery({
  queryKey: computed(() => ['audit', auth.organizationId, page.value, pageSize.value]),
  queryFn: () => api.auditLog(page.value, pageSize.value),
  placeholderData: keepPreviousData,
  retry: (n, e) => !(e instanceof ApiError && e.problem.status === 403) && n < 2,
})
const forbidden = computed(() => log.error.value instanceof ApiError && log.error.value.problem.status === 403)
// vue-i18n reads dots as nesting, so 'passport.published' is stored as 'passport_published'
const actionLabel = (a: string) => {
  const key = `activity.actions.${a.replace(/\./g, '_')}`
  return te(key) ? t(key) : a
}

/** A short, safe summary of the stored metadata (never the raw JSON dump). */
function summary(d: Record<string, unknown>): string {
  const parts: string[] = []
  if (typeof d.passportVersion === 'number') parts.push(`v${d.passportVersion}`)
  if (typeof d.type === 'string') parts.push(te(`events.types.${d.type}`) ? t(`events.types.${d.type}`) : d.type)
  if (typeof d.reason === 'string') parts.push(`„${d.reason}”`)
  if (typeof d.errorCode === 'string') parts.push(d.errorCode)
  if (typeof d.status === 'string') parts.push(d.status)
  const hash = (d.checksum ?? d.sha256) as string | undefined
  if (typeof hash === 'string') parts.push(shortHash(hash))
  return parts.join(' · ')
}
</script>

<template>
  <section>
    <PageHeader :title="t('nav.activity')" :intro="t('activity.intro')" />
    <p v-if="forbidden" class="tp-card mt-6 text-muted" role="alert">{{ t('activity.ownersOnly') }}</p>
    <p v-else-if="log.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="log.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!log.data.value?.items.length" class="tp-card mt-6 text-center text-muted">{{ t('activity.empty') }}</div>
    <div v-else class="tp-card mt-6 overflow-hidden p-0 md:p-0">
    <ol class="divide-y divide-brand/5">
      <li v-for="e in log.data.value.items" :key="e.id" class="flex flex-wrap items-baseline gap-x-4 gap-y-1 px-4 py-3 text-sm">
        <time :datetime="e.createdAt" class="w-40 shrink-0 text-muted">{{ fd(e.createdAt, 'short') }}</time>
        <span class="font-medium text-brand-ink">{{ actionLabel(e.action) }}</span>
        <span class="text-muted">{{ e.actorName ?? t('activity.system') }}</span>
        <span v-if="summary(e.details)" class="font-mono text-xs text-muted">{{ summary(e.details) }}</span>
      </li>
    </ol>
    <Pagination v-model:page="page" v-model:page-size="pageSize" :total="log.data.value.total" :sizes="[10, 25, 50]" />
    </div>
    <p class="mt-3 text-xs text-muted">{{ t('activity.note') }}</p>
  </section>
</template>
