<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, publicApi } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, locale } = useI18n()
const auth = useAuthStore()
// Revoked passports keep their QR (the page explains the revocation), but labels are for products in use
const list = useQuery({ queryKey: computed(() => ['passports', auth.organizationId, 'ACTIVE']), queryFn: () => api.passports('ACTIVE') })
const print = () => window.print()
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3 print:hidden">
      <div>
        <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.qrCodes') }}</h1>
        <p class="mt-1 text-muted">{{ t('qr.intro') }}</p>
      </div>
      <button v-if="list.data.value?.length" type="button" class="tp-btn-primary" @click="print">{{ t('qr.print') }}</button>
    </div>
    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="list.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!list.data.value?.length" class="tp-card mt-6 text-center text-muted">{{ t('qr.empty') }}</div>
    <ul v-else class="qr-sheet mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
      <li v-for="p in list.data.value" :key="p.publicId" class="qr-label rounded-lg border border-dashed border-brand/30 bg-white p-3 text-center">
        <img :src="publicApi.qrUrl(p.publicId, 'svg')" :alt="t('publish.qrAlt', { id: p.publicId })" class="mx-auto aspect-square w-full max-w-40" />
        <p class="mt-2 text-sm font-medium leading-tight text-brand-ink">{{ name(p.productName, p.sku) }}</p>
        <p class="font-mono text-xs">{{ p.publicId }}</p>
        <p class="text-[10px] text-muted">{{ t('qr.scan') }}</p>
        <div class="mt-2 flex justify-center gap-3 text-sm print:hidden">
          <a :href="publicApi.qrUrl(p.publicId, 'png')" :download="`${p.publicId}.png`" class="tp-link">PNG</a>
          <a :href="publicApi.qrUrl(p.publicId, 'svg')" :download="`${p.publicId}.svg`" class="tp-link">SVG</a>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
@media print {
  .qr-sheet { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6mm; margin: 0; }
  .qr-label { break-inside: avoid; border-color: #999; }
}
</style>
