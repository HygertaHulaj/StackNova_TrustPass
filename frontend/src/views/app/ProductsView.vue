<script setup lang="ts">
import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { compositionState } from '@/features/products/composition'
import { api, type ProductQuery } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, n, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const PAGE_SIZE = 20

const search = ref('')
const debounced = ref('')
const status = ref<ProductQuery['status']>('DRAFT')
const page = ref(1)
let timer: ReturnType<typeof setTimeout> | undefined
watch(search, (v) => {
  clearTimeout(timer)
  timer = setTimeout(() => {
    debounced.value = v.trim()
    page.value = 1
  }, 300)
})
watch(status, () => (page.value = 1))

const params = computed(() => ({ page: page.value, pageSize: PAGE_SIZE, q: debounced.value, status: status.value }))
const list = useQuery({
  queryKey: computed(() => ['products', auth.organizationId, params.value]),
  queryFn: () => api.listProducts(params.value),
  placeholderData: keepPreviousData,
})
const pages = computed(() => Math.max(1, Math.ceil((list.data.value?.total ?? 0) / PAGE_SIZE)))
const displayName = (name: Record<string, string>, sku: string) =>
  name[locale.value] ?? name.en ?? name.sq ?? sku
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.products') }}</h1>
      <RouterLink v-if="auth.canWrite" :to="{ name: 'product-new' }" class="tp-btn-primary">{{ t('products.new') }}</RouterLink>
    </div>
    <div class="mt-4 flex flex-wrap gap-3" role="search">
      <div class="min-w-60 flex-1">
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
    <div v-else-if="list.data.value" class="tp-card mt-6 overflow-x-auto p-0 md:p-0" tabindex="0" role="region"
      :aria-label="t('products.caption', { total: list.data.value.total })">
      <table class="w-full text-left text-sm">
        <caption class="sr-only">{{ t('products.caption', { total: list.data.value.total }) }}</caption>
        <thead class="border-b border-brand/10 text-muted">
          <tr>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.name') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">SKU</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.granularity') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.composition') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.updated') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.status') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.passport') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in list.data.value.items" :key="p.id" class="border-b border-brand/5 last:border-0 hover:bg-surface">
            <td class="px-4 py-3">
              <RouterLink :to="{ name: 'product-edit', params: { id: p.id } }" class="inline-flex min-h-6 items-center font-medium text-accent-strong underline-offset-2 hover:underline">
                {{ displayName(p.name, p.sku) }}
              </RouterLink>
            </td>
            <td class="px-4 py-3 font-mono">{{ p.sku }}</td>
            <td class="px-4 py-3">{{ t(`granularity.${p.granularity}`) }}</td>
            <td class="px-4 py-3" :class="compositionState(p.compositionTotalBasisPoints, 1) === 'exact' ? 'text-accent-strong' : 'text-warning'">
              {{ n(p.compositionTotalBasisPoints / 100, { maximumFractionDigits: 2 }) }} %
            </td>
            <td class="px-4 py-3">{{ fd(p.updatedAt, 'short') }}</td>
            <td class="px-4 py-3">{{ p.status === 'DRAFT' ? t('products.active') : t(`status.${p.status}`) }}</td>
            <td class="px-4 py-3">
              <a v-if="p.publicId" :href="`/p/${p.publicId}`" target="_blank" rel="noopener" class="tp-link">
                {{ t('products.publishedVersion', { n: p.publishedVersion }) }} ↗
              </a>
              <span v-else class="text-muted">{{ t('products.notPublished') }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <nav v-if="pages > 1" class="mt-4 flex items-center justify-end gap-3" :aria-label="t('products.pagination')">
      <button type="button" class="tp-btn-secondary" :disabled="page <= 1" @click="page--">{{ t('common.previous') }}</button>
      <span class="text-sm text-muted">{{ t('products.page', { page, pages }) }}</span>
      <button type="button" class="tp-btn-secondary" :disabled="page >= pages" @click="page++">{{ t('common.next') }}</button>
    </nav>
  </section>
</template>
