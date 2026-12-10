<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { api, publicApi } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const status = ref<'' | 'ACTIVE' | 'REVOKED'>('')
const list = useQuery({
  queryKey: computed(() => ['passports', auth.organizationId, status.value]),
  queryFn: () => api.passports(status.value || undefined),
})
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
</script>

<template>
  <section>
    <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.passports') }}</h1>
    <p class="mt-1 text-muted">{{ t('passports.intro') }}</p>
    <div class="mt-4">
      <label for="pp-status" class="tp-label">{{ t('products.status') }}</label>
      <select id="pp-status" v-model="status" class="tp-input max-w-xs">
        <option value="">{{ t('products.allStatuses') }}</option>
        <option value="ACTIVE">{{ t('passports.ACTIVE') }}</option>
        <option value="REVOKED">{{ t('passports.REVOKED') }}</option>
      </select>
    </div>
    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="list.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!list.data.value?.length" class="tp-card mt-6 text-center text-muted">{{ t('passports.empty') }}</div>
    <div v-else class="tp-card mt-6 overflow-x-auto p-0 md:p-0" tabindex="0" role="region" :aria-label="t('nav.passports')">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-brand/10 text-muted">
          <tr>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('passports.id') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.name') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('publish.version') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('products.status') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('passports.lastPublished') }}</th>
            <th scope="col" class="px-4 py-3 font-medium">{{ t('nav.certificates') }}</th>
            <th scope="col" class="px-4 py-3 font-medium"><span class="sr-only">{{ t('passports.links') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in list.data.value" :key="p.publicId" class="border-b border-brand/5 last:border-0 hover:bg-surface">
            <td class="px-4 py-3 font-mono">{{ p.publicId }}</td>
            <td class="px-4 py-3">
              <RouterLink :to="{ name: 'product-edit', params: { id: p.productId }, query: { step: '4' } }" class="tp-link">{{ name(p.productName, p.sku) }}</RouterLink>
              <span class="block font-mono text-xs text-muted">{{ p.sku }}</span>
            </td>
            <td class="px-4 py-3">v{{ p.currentVersion }}</td>
            <td class="px-4 py-3">
              <span class="rounded px-2 py-0.5" :class="p.status === 'REVOKED' ? 'bg-danger/10 text-danger' : 'bg-accent-strong/10 text-accent-strong'">
                {{ p.status === 'REVOKED' ? '✕' : '✓' }} {{ t(`passports.${p.status}`) }}
              </span>
            </td>
            <td class="px-4 py-3">{{ fd(p.lastPublishedAt, 'short') }}</td>
            <td class="px-4 py-3">{{ p.evidenceCount }}</td>
            <td class="px-4 py-3">
              <div class="flex flex-wrap gap-3">
                <a :href="p.publicUrl" target="_blank" rel="noopener" class="tp-link">{{ t('passports.open') }} ↗</a>
                <a :href="publicApi.qrUrl(p.publicId, 'png')" :download="`${p.publicId}.png`" class="tp-link">QR</a>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
