<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { Printer } from 'lucide-vue-next'
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import PageHeader from '@/components/ui/PageHeader.vue'
import Pagination from '@/components/ui/Pagination.vue'
import { usePaged } from '@/features/paging'
import { api, publicApi } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, locale } = useI18n()
const auth = useAuthStore()
// Revoked passports keep their QR (the page explains the revocation), but labels are for products in use
const list = useQuery({ queryKey: computed(() => ['passports', auth.organizationId, 'ACTIVE']), queryFn: () => api.passports('ACTIVE') })
const all = computed(() => list.data.value ?? [])
const { page, pageSize, pageRows } = usePaged(all, 12)
// Printing always prints every label, not only the page on screen
const printingAll = ref(false)
const shown = computed(() => (printingAll.value ? all.value : pageRows.value))
async function print(): Promise<void> {
  printingAll.value = true
  await nextTick()
  window.print()
  printingAll.value = false
}
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
</script>

<template>
  <section>
    <PageHeader class="print:hidden" :title="t('nav.qrCodes')" :intro="t('qr.intro')">
      <template v-if="all.length" #actions>
        <button type="button" class="tp-btn-primary" @click="print"><Printer class="h-4 w-4" aria-hidden="true" />{{ t('qr.printAll', { n: all.length }) }}</button>
      </template>
    </PageHeader>
    <p v-if="list.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="list.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <div v-else-if="!all.length" class="tp-card mt-6 text-center text-muted">{{ t('qr.empty') }}</div>
    <template v-else>
      <ul class="qr-sheet mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        <li v-for="p in shown" :key="p.publicId" class="qr-label flex h-full flex-col items-center rounded-lg border border-dashed border-brand/30 bg-white p-3 text-center">
          <img :src="publicApi.qrUrl(p.publicId, 'svg')" :alt="t('publish.qrAlt', { id: p.publicId })" class="aspect-square w-full max-w-40" loading="lazy" />
          <p class="mt-2 line-clamp-2 min-h-10 text-sm font-medium leading-5 text-brand-ink">{{ name(p.productName, p.sku) }}</p>
          <p class="font-mono text-xs">{{ p.publicId }}</p>
          <p class="text-[10px] text-muted">{{ t('qr.scan') }}</p>
          <div class="mt-auto flex justify-center gap-3 pt-2 text-sm print:hidden">
            <a :href="publicApi.qrUrl(p.publicId, 'png')" :download="`${p.publicId}.png`" class="tp-link">PNG</a>
            <a :href="publicApi.qrUrl(p.publicId, 'svg')" :download="`${p.publicId}.svg`" class="tp-link">SVG</a>
          </div>
        </li>
      </ul>
      <div class="tp-card mt-4 overflow-hidden p-0 md:p-0 print:hidden">
        <Pagination v-model:page="page" v-model:page-size="pageSize" :total="all.length" :sizes="[12, 24, 48]" />
      </div>
    </template>
  </section>
</template>

<style scoped>
@media print {
  .qr-sheet { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6mm; margin: 0; }
  .qr-label { break-inside: avoid; border-color: #999; }
}
</style>
