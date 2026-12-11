<script setup lang="ts">
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { computed, useId } from 'vue'
import { useI18n } from 'vue-i18n'

/** One pagination bar for every list: "Showing a–b of n", rows per page, numbered pages with ellipsis. */
const props = withDefaults(defineProps<{ total: number; sizes?: number[] }>(), { sizes: () => [10, 20, 50] })
const page = defineModel<number>('page', { required: true })
const pageSize = defineModel<number>('pageSize', { required: true })
const { t } = useI18n()
const id = useId()

const pages = computed(() => Math.max(1, Math.ceil(props.total / pageSize.value)))
const from = computed(() => (props.total === 0 ? 0 : (page.value - 1) * pageSize.value + 1))
const to = computed(() => Math.min(props.total, page.value * pageSize.value))
/** 1 … 4 5 6 … 12 */
const items = computed<(number | '…')[]>(() => {
  const n = pages.value
  if (n <= 7) return Array.from({ length: n }, (_, i) => i + 1)
  const p = page.value
  const set = new Set([1, n, p - 1, p, p + 1].filter((x) => x >= 1 && x <= n))
  const sorted = [...set].sort((a, b) => a - b)
  const out: (number | '…')[] = []
  sorted.forEach((x, i) => {
    if (i && x - sorted[i - 1]! > 1) out.push('…')
    out.push(x)
  })
  return out
})
function go(p: number): void {
  page.value = Math.min(Math.max(1, p), pages.value)
}
function resize(e: Event): void {
  pageSize.value = Number((e.target as HTMLSelectElement).value)
  page.value = 1
}
</script>

<template>
  <div class="flex flex-col gap-3 border-t border-brand/10 px-4 py-3 text-sm sm:flex-row sm:items-center sm:justify-between" data-testid="pagination">
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-muted">
      <span aria-live="polite">{{ t('pagination.showing', { from, to, total }) }}</span>
      <span class="flex items-center gap-2">
        <label :for="id">{{ t('pagination.perPage') }}</label>
        <select :id="id" :value="pageSize" class="min-h-9 rounded-md border border-muted/50 bg-white px-2 text-ink" @change="resize">
          <option v-for="s in sizes" :key="s" :value="s">{{ s }}</option>
        </select>
      </span>
    </div>
    <nav v-if="pages > 1" class="flex items-center gap-1" :aria-label="t('pagination.label')">
      <button type="button" class="tp-page-btn" :disabled="page <= 1" :aria-label="t('common.previous')" @click="go(page - 1)">
        <ChevronLeft class="h-4 w-4" aria-hidden="true" />
      </button>
      <template v-for="(it, i) in items" :key="i">
        <span v-if="it === '…'" class="px-1 text-muted" aria-hidden="true">…</span>
        <button v-else type="button" class="tp-page-btn" :class="it === page ? 'border-brand bg-brand text-white hover:bg-brand' : ''"
          :aria-current="it === page ? 'page' : undefined" :aria-label="t('pagination.page', { n: it })" @click="go(it)">{{ it }}</button>
      </template>
      <button type="button" class="tp-page-btn" :disabled="page >= pages" :aria-label="t('common.next')" @click="go(page + 1)">
        <ChevronRight class="h-4 w-4" aria-hidden="true" />
      </button>
    </nav>
  </div>
</template>
