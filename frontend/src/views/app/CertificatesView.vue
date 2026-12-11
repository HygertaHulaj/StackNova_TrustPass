<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { certificateState, type CertificateState } from '@/features/passport/evidence'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const list = useQuery({ queryKey: computed(() => ['evidence-overview', auth.organizationId]), queryFn: api.evidenceOverview })
const filter = ref<'' | CertificateState>('')
const rows = computed(() =>
  (list.data.value ?? []).map((d) => ({ ...d, state: certificateState(d.expiryDate) })).filter((d) => !filter.value || d.state === filter.value),
)
const counts = computed(() => {
  const c: Record<CertificateState, number> = { expired: 0, expiring: 0, valid: 0, none: 0 }
  for (const d of list.data.value ?? []) c[certificateState(d.expiryDate)]++
  return c
})
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
const TONE: Record<CertificateState, string> = {
  expired: 'bg-danger/10 text-danger',
  expiring: 'bg-warning/10 text-warning',
  valid: 'bg-accent-strong/10 text-accent-strong',
  none: 'bg-surface text-muted',
}
const ICON: Record<CertificateState, string> = { expired: '✕', expiring: '!', valid: '✓', none: '–' }
</script>

<template>
  <section>
    <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.certificates') }}</h1>
    <p class="mt-1 text-muted">{{ t('certificates.intro') }}</p>
    <div v-if="list.data.value?.length" class="mt-4 grid gap-3 sm:grid-cols-4">
      <button v-for="s in (['expired', 'expiring', 'valid', 'none'] as const)" :key="s" type="button"
        class="tp-card text-left" :class="filter === s ? 'ring-2 ring-brand' : ''" :aria-pressed="filter === s"
        @click="filter = filter === s ? '' : s">
        <span class="block text-2xl font-semibold" :class="TONE[s].split(' ')[1]">{{ counts[s] }}</span>
        <span class="text-sm text-muted">{{ t(`certificates.state.${s}`) }}</span>
      </button>
    </div>
    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="list.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!list.data.value?.length" class="tp-card mt-6 text-center text-muted">{{ t('certificates.empty') }}</div>
    <div v-else class="tp-card mt-6 overflow-x-auto p-0 md:p-0" tabindex="0" role="region" :aria-label="t('nav.certificates')">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-brand/10 text-muted">
          <tr>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('evidence.docTitle') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.name') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('evidence.issuer') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('evidence.expiryDate') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.status') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('evidence.visibilityLabel') }}</th>
            <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">{{ t('evidence.download') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in rows" :key="d.id" class="border-b border-brand/5 last:border-0 hover:bg-surface">
            <td class="px-4 py-3">
              <span class="font-medium">{{ d.title }}</span>
              <span class="block text-xs text-muted">{{ t(`evidence.types.${d.documentType}`) }}<template v-if="d.certificateNumber"> · {{ d.certificateNumber }}</template></span>
            </td>
            <td class="px-4 py-3">
              <RouterLink :to="{ name: 'product-edit', params: { id: d.productId }, query: { step: '4' } }" class="tp-link">{{ name(d.productName, d.sku) }}</RouterLink>
            </td>
            <td class="px-4 py-3">{{ d.issuer }}</td>
            <td class="px-4 py-3">{{ d.expiryDate ? fd(d.expiryDate, 'date') : '—' }}</td>
            <td class="px-4 py-3"><span class="whitespace-nowrap rounded px-2 py-0.5" :class="TONE[d.state]">{{ ICON[d.state] }} {{ t(`certificates.state.${d.state}`) }}</span></td>
            <td class="px-4 py-3">
              {{ t(`evidence.visibility.${d.visibility}`) }}
              <span class="block text-xs text-muted">{{ d.firstPublishedVersion ? t('events.publishedIn', { n: d.firstPublishedVersion }) : t('events.notPublished') }}</span>
            </td>
            <td class="px-4 py-3"><a :href="api.evidenceFileUrl(d.productId, d.id)" class="tp-link">{{ t('evidence.download') }}</a></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="mt-3 text-xs text-muted">{{ t('evidence.selfDeclared') }}</p>
  </section>
</template>
