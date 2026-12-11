<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/components/ui/PageHeader.vue'
import Pagination from '@/components/ui/Pagination.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useDates } from '@/features/dates'
import { usePaged } from '@/features/paging'
import { api, publicApi } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const status = ref<'' | 'ACTIVE' | 'REVOKED'>('')
const search = ref('')
const list = useQuery({
  queryKey: computed(() => ['passports', auth.organizationId, status.value]),
  queryFn: () => api.passports(status.value || undefined),
})
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
const rows = computed(() => {
  const q = search.value.trim().toLowerCase()
  return (list.data.value ?? []).filter(
    (p) => !q || [p.publicId, p.sku, ...Object.values(p.productName)].some((x) => x.toLowerCase().includes(q)),
  )
})
const { page, pageSize, pageRows } = usePaged(rows)
const tone = (s: string) => (s === 'REVOKED' ? 'bad' : 'ok')
</script>

<template>
  <section>
    <PageHeader :title="t('nav.passports')" :intro="t('passports.intro')" />
    <div class="mt-4 flex flex-wrap gap-3" role="search">
      <div class="min-w-56 flex-1">
        <label for="pp-q" class="tp-label">{{ t('products.search') }}</label>
        <input id="pp-q" v-model="search" type="search" class="tp-input" :placeholder="t('passports.searchHint')" />
      </div>
      <div>
        <label for="pp-status" class="tp-label">{{ t('products.status') }}</label>
        <select id="pp-status" v-model="status" class="tp-input">
          <option value="">{{ t('products.allStatuses') }}</option>
          <option value="ACTIVE">{{ t('passports.ACTIVE') }}</option>
          <option value="REVOKED">{{ t('passports.REVOKED') }}</option>
        </select>
      </div>
    </div>
    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="list.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!list.data.value?.length" class="tp-card mt-6 text-center text-muted">{{ t('passports.empty') }}</div>
    <div v-else class="tp-card mt-6 overflow-hidden p-0 md:p-0">
      <p v-if="!rows.length" class="p-6 text-center text-muted">{{ t('products.noMatches') }}</p>
      <template v-else>
        <!-- Phones: one card per passport -->
        <ul class="divide-y divide-brand/5 md:hidden">
          <li v-for="p in pageRows" :key="p.publicId" class="space-y-1 p-4">
            <div class="flex items-start justify-between gap-3">
              <RouterLink :to="{ name: 'product-edit', params: { id: p.productId }, query: { step: '4' } }" class="tp-link">{{ name(p.productName, p.sku) }}</RouterLink>
              <StatusBadge :tone="tone(p.status)" :label="t(`passports.${p.status}`)" />
            </div>
            <p class="font-mono text-xs text-muted">{{ p.publicId }} · v{{ p.currentVersion }}</p>
            <p class="text-xs text-muted">{{ fd(p.lastPublishedAt, 'short') }} · {{ t('nav.certificates') }}: {{ p.evidenceCount }}</p>
            <div class="flex gap-4 pt-1 text-sm">
              <a :href="p.publicUrl" target="_blank" rel="noopener" class="tp-link">{{ t('passports.open') }} ↗</a>
              <a :href="publicApi.qrUrl(p.publicId, 'png')" :download="`${p.publicId}.png`" class="tp-link">QR</a>
            </div>
          </li>
        </ul>
        <!-- Larger screens: table -->
        <div class="hidden overflow-x-auto md:block" tabindex="0" role="region" :aria-label="t('nav.passports')">
          <table class="w-full text-left text-sm">
            <thead class="border-b border-brand/10 bg-surface/60">
              <tr>
                <th scope="col" class="tp-th">{{ t('products.name') }}</th>
                <th scope="col" class="tp-th">{{ t('passports.id') }}</th>
                <th scope="col" class="tp-th">{{ t('publish.version') }}</th>
                <th scope="col" class="tp-th">{{ t('products.status') }}</th>
                <th scope="col" class="tp-th">{{ t('passports.lastPublished') }}</th>
                <th scope="col" class="tp-th text-right">{{ t('nav.certificates') }}</th>
                <th scope="col" class="tp-th"><span class="sr-only">{{ t('passports.links') }}</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in pageRows" :key="p.publicId" class="border-b border-brand/5 last:border-0 hover:bg-surface">
                <td class="tp-td">
                  <RouterLink :to="{ name: 'product-edit', params: { id: p.productId }, query: { step: '4' } }" class="tp-link">{{ name(p.productName, p.sku) }}</RouterLink>
                  <span class="block font-mono text-xs text-muted">{{ p.sku }}</span>
                </td>
                <td class="tp-td whitespace-nowrap font-mono text-xs">{{ p.publicId }}</td>
                <td class="tp-td">v{{ p.currentVersion }}</td>
                <td class="tp-td"><StatusBadge :tone="tone(p.status)" :label="t(`passports.${p.status}`)" /></td>
                <td class="tp-td whitespace-nowrap">{{ fd(p.lastPublishedAt, 'short') }}</td>
                <td class="tp-td text-right">{{ p.evidenceCount }}</td>
                <td class="tp-td">
                  <div class="flex justify-end gap-3 whitespace-nowrap">
                    <a :href="p.publicUrl" target="_blank" rel="noopener" class="tp-link">{{ t('passports.open') }} ↗</a>
                    <a :href="publicApi.qrUrl(p.publicId, 'png')" :download="`${p.publicId}.png`" class="tp-link">QR</a>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
      <Pagination v-model:page="page" v-model:page-size="pageSize" :total="rows.length" />
    </div>
  </section>
</template>
