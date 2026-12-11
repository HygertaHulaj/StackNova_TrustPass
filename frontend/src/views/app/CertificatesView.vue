<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/components/ui/PageHeader.vue'
import Pagination from '@/components/ui/Pagination.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { Tone } from '@/components/ui/tone'
import { useDates } from '@/features/dates'
import { usePaged } from '@/features/paging'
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
const { page, pageSize, pageRows } = usePaged(rows)
const counts = computed(() => {
  const c: Record<CertificateState, number> = { expired: 0, expiring: 0, valid: 0, none: 0 }
  for (const d of list.data.value ?? []) c[certificateState(d.expiryDate)]++
  return c
})
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
const TONE: Record<CertificateState, Tone> = { expired: 'bad', expiring: 'warn', valid: 'ok', none: 'muted' }
const NUM: Record<CertificateState, string> = { expired: 'text-danger', expiring: 'text-warning', valid: 'text-accent-strong', none: 'text-muted' }
</script>

<template>
  <section>
    <PageHeader :title="t('nav.certificates')" :intro="t('certificates.intro')" />
    <div v-if="list.data.value?.length" class="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
      <button v-for="s in (['expired', 'expiring', 'valid', 'none'] as const)" :key="s" type="button"
        class="tp-card flex h-full flex-col items-start p-4 text-left transition-shadow hover:shadow-md md:p-4" :class="filter === s ? 'ring-2 ring-brand' : ''"
        :aria-pressed="filter === s" @click="filter = filter === s ? '' : s">
        <span class="block text-3xl font-semibold" :class="NUM[s]">{{ counts[s] }}</span>
        <span class="mt-1 text-sm text-muted">{{ t(`certificates.state.${s}`) }}</span>
      </button>
    </div>
    <p v-if="filter" class="mt-3 text-sm">
      {{ t('certificates.filtered', { state: t(`certificates.state.${filter}`) }) }}
      <button type="button" class="tp-link ml-1" @click="filter = ''">{{ t('certificates.clearFilter') }}</button>
    </p>
    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="list.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!list.data.value?.length" class="tp-card mt-6 text-center text-muted">{{ t('certificates.empty') }}</div>
    <div v-else class="tp-card mt-6 overflow-hidden p-0 md:p-0">
      <p v-if="!rows.length" class="p-6 text-center text-muted">{{ t('products.noMatches') }}</p>
      <template v-else>
        <ul class="divide-y divide-brand/5 md:hidden">
          <li v-for="d in pageRows" :key="d.id" class="space-y-1 p-4">
            <div class="flex items-start justify-between gap-3">
              <p class="font-medium text-brand-ink">{{ d.title }}</p>
              <StatusBadge :tone="TONE[d.state]" :label="t(`certificates.state.${d.state}`)" />
            </div>
            <p class="text-xs text-muted">{{ t(`evidence.types.${d.documentType}`) }} · {{ d.issuer }}</p>
            <RouterLink :to="{ name: 'product-edit', params: { id: d.productId }, query: { step: '4' } }" class="tp-link text-sm">{{ name(d.productName, d.sku) }}</RouterLink>
            <p class="text-xs text-muted">{{ t('evidence.expiryDate') }}: {{ d.expiryDate ? fd(d.expiryDate, 'date') : '—' }} · {{ t(`evidence.visibility.${d.visibility}`) }}</p>
            <a :href="api.evidenceFileUrl(d.productId, d.id)" class="tp-link text-sm">{{ t('evidence.download') }}</a>
          </li>
        </ul>
        <div class="hidden overflow-x-auto md:block" tabindex="0" role="region" :aria-label="t('nav.certificates')">
          <table class="w-full text-left text-sm">
            <thead class="border-b border-brand/10 bg-surface/60">
              <tr>
                <th scope="col" class="tp-th">{{ t('evidence.docTitle') }}</th>
                <th scope="col" class="tp-th">{{ t('products.name') }}</th>
                <th scope="col" class="tp-th">{{ t('evidence.issuer') }}</th>
                <th scope="col" class="tp-th">{{ t('evidence.expiryDate') }}</th>
                <th scope="col" class="tp-th">{{ t('products.status') }}</th>
                <th scope="col" class="tp-th">{{ t('evidence.visibilityLabel') }}</th>
                <th scope="col" class="tp-th"><span class="sr-only">{{ t('evidence.download') }}</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="d in pageRows" :key="d.id" class="border-b border-brand/5 last:border-0 hover:bg-surface">
                <td class="tp-td">
                  <span class="font-medium">{{ d.title }}</span>
                  <span class="block text-xs text-muted">{{ t(`evidence.types.${d.documentType}`) }}<template v-if="d.certificateNumber"> · {{ d.certificateNumber }}</template></span>
                </td>
                <td class="tp-td">
                  <RouterLink :to="{ name: 'product-edit', params: { id: d.productId }, query: { step: '4' } }" class="tp-link">{{ name(d.productName, d.sku) }}</RouterLink>
                </td>
                <td class="tp-td">{{ d.issuer }}</td>
                <td class="tp-td whitespace-nowrap">{{ d.expiryDate ? fd(d.expiryDate, 'date') : '—' }}</td>
                <td class="tp-td"><StatusBadge :tone="TONE[d.state]" :label="t(`certificates.state.${d.state}`)" /></td>
                <td class="tp-td">
                  {{ t(`evidence.visibility.${d.visibility}`) }}
                  <span class="block text-xs text-muted">{{ d.firstPublishedVersion ? t('events.publishedIn', { n: d.firstPublishedVersion }) : t('events.notPublished') }}</span>
                </td>
                <td class="tp-td text-right"><a :href="api.evidenceFileUrl(d.productId, d.id)" class="tp-link">{{ t('evidence.download') }}</a></td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
      <Pagination v-model:page="page" v-model:page-size="pageSize" :total="rows.length" />
    </div>
    <p class="mt-3 text-xs text-muted">{{ t('evidence.selfDeclared') }}</p>
  </section>
</template>
