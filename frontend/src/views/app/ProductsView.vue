<script setup lang="ts">
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/components/ui/PageHeader.vue'
import Pagination from '@/components/ui/Pagination.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useDates } from '@/features/dates'
import { compositionState } from '@/features/products/composition'
import { api, type ProductQuery } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, n, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()

const search = ref('')
const debounced = ref('')
const status = ref<ProductQuery['status']>('DRAFT')
const page = ref(1)
const pageSize = ref(10)
let timer: ReturnType<typeof setTimeout> | undefined
watch(search, (v) => {
  clearTimeout(timer)
  timer = setTimeout(() => {
    debounced.value = v.trim()
    page.value = 1
  }, 300)
})
watch(status, () => (page.value = 1))

const params = computed(() => ({ page: page.value, pageSize: pageSize.value, q: debounced.value, status: status.value }))
const list = useQuery({
  queryKey: computed(() => ['products', auth.organizationId, params.value]),
  queryFn: () => api.listProducts(params.value),
  placeholderData: keepPreviousData,
})
// The product list carries the version only; the passport status (ACTIVE / REVOKED) comes from the passports list.
const passports = useQuery({ queryKey: computed(() => ['passports', auth.organizationId, '']), queryFn: () => api.passports() })
const revoked = computed(() => new Set((passports.data.value ?? []).filter((x) => x.status === 'REVOKED').map((x) => x.publicId)))
const displayName = (name: Record<string, string>, sku: string) =>
  name[locale.value] ?? name.en ?? name.sq ?? sku
</script>

<template>
  <section>
    <PageHeader :title="t('nav.products')" :intro="t('products.intro')">
      <template v-if="auth.canWrite" #actions>
        <RouterLink :to="{ name: 'product-new' }" class="tp-btn-primary">{{ t('products.new') }}</RouterLink>
      </template>
    </PageHeader>
    <div class="mt-4 flex flex-wrap gap-3" role="search">
      <div class="min-w-56 flex-1">
        <label for="q" class="tp-label">{{ t('products.search') }}</label>
        <input id="q" v-model="search" type="search" class="tp-input" maxlength="100" :placeholder="t('products.searchHint')" />
      </div>
      <div>
        <label for="status" class="tp-label">{{ t('products.status') }}</label>
        <select id="status" v-model="status" class="tp-input">
          <option value="DRAFT">{{ t('products.active') }}</option>
          <option value="ARCHIVED">{{ t('status.ARCHIVED') }}</option>
          <option value="">{{ t('products.allStatuses') }}</option>
        </select>
      </div>
    </div>

    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <div v-else-if="list.isError.value" class="mt-6 rounded-md bg-danger/10 p-4 text-danger" role="alert">
      {{ t('common.loadFailed') }}
      <button type="button" class="ml-2 underline" @click="list.refetch()">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="list.data.value && list.data.value.items.length === 0" class="tp-card mt-6 text-center">
      <p class="text-muted">{{ debounced || status !== 'DRAFT' ? t('products.noMatches') : t('products.empty') }}</p>
      <RouterLink v-if="auth.canWrite && !debounced" :to="{ name: 'product-new' }" class="tp-btn-primary mt-4">{{ t('products.new') }}</RouterLink>
    </div>
    <div v-else-if="list.data.value" class="tp-card mt-6 overflow-hidden p-0 md:p-0">
      <!-- Phones: cards -->
      <ul class="divide-y divide-brand/5 md:hidden">
        <li v-for="p in list.data.value.items" :key="p.id" class="space-y-1 p-4">
          <div class="flex items-start justify-between gap-3">
            <RouterLink :to="{ name: 'product-edit', params: { id: p.id } }" class="tp-link">{{ displayName(p.name, p.sku) }}</RouterLink>
            <StatusBadge v-if="p.publicId && revoked.has(p.publicId)" tone="bad" :label="t('products.revokedVersion', { n: p.publishedVersion })" />
            <StatusBadge v-else-if="p.publicId" tone="ok" :label="t('products.publishedVersion', { n: p.publishedVersion })" />
            <StatusBadge v-else tone="muted" :label="t('products.notPublished')" />
          </div>
          <p class="font-mono text-xs text-muted">{{ p.sku }}</p>
          <p class="text-xs text-muted">{{ t(`granularity.${p.granularity}`) }} · {{ t('products.composition') }} {{ n(p.compositionTotalBasisPoints / 100, { maximumFractionDigits: 2 }) }} % · {{ fd(p.updatedAt, 'short') }}</p>
        </li>
      </ul>
      <!-- Larger screens: table -->
      <div class="hidden overflow-x-auto md:block" tabindex="0" role="region" :aria-label="t('products.caption', { total: list.data.value.total })">
        <table class="w-full text-left text-sm">
          <caption class="sr-only">{{ t('products.caption', { total: list.data.value.total }) }}</caption>
          <thead class="border-b border-brand/10 bg-surface/60">
            <tr>
              <th scope="col" class="tp-th">{{ t('products.name') }}</th>
              <th scope="col" class="tp-th">SKU</th>
              <th scope="col" class="tp-th">{{ t('products.granularity') }}</th>
              <th scope="col" class="tp-th text-right">{{ t('products.composition') }}</th>
              <th scope="col" class="tp-th">{{ t('products.updated') }}</th>
              <th scope="col" class="tp-th">{{ t('products.status') }}</th>
              <th scope="col" class="tp-th">{{ t('products.passport') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in list.data.value.items" :key="p.id" class="border-b border-brand/5 last:border-0 hover:bg-surface">
              <td class="tp-td">
                <RouterLink :to="{ name: 'product-edit', params: { id: p.id } }" class="tp-link">{{ displayName(p.name, p.sku) }}</RouterLink>
              </td>
              <td class="tp-td whitespace-nowrap font-mono text-xs">{{ p.sku }}</td>
              <td class="tp-td whitespace-nowrap">{{ t(`granularity.${p.granularity}`) }}</td>
              <td class="tp-td text-right" :class="compositionState(p.compositionTotalBasisPoints, 1) === 'exact' ? 'text-accent-strong' : 'text-warning'">
                {{ n(p.compositionTotalBasisPoints / 100, { maximumFractionDigits: 2 }) }} %
              </td>
              <td class="tp-td whitespace-nowrap">{{ fd(p.updatedAt, 'short') }}</td>
              <td class="tp-td"><StatusBadge :tone="p.status === 'DRAFT' ? 'info' : 'muted'" :label="p.status === 'DRAFT' ? t('products.active') : t(`status.${p.status}`)" /></td>
              <td class="tp-td whitespace-nowrap">
                <a v-if="p.publicId" :href="`/p/${p.publicId}`" target="_blank" rel="noopener" class="inline-flex items-center gap-1" :aria-label="`${t('passports.open')} ${p.publicId}`">
                  <StatusBadge v-if="revoked.has(p.publicId)" tone="bad" :label="t('products.revokedVersion', { n: p.publishedVersion })" />
                  <StatusBadge v-else tone="ok" :label="t('products.publishedVersion', { n: p.publishedVersion })" />
                  <span class="text-accent-strong" aria-hidden="true">↗</span>
                </a>
                <StatusBadge v-else tone="muted" :label="t('products.notPublished')" />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <Pagination v-model:page="page" v-model:page-size="pageSize" :total="list.data.value.total" />
    </div>
  </section>
</template>
