<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { compositionState, FULL, totalBp } from '@/features/products/composition'
import { emptyMaterial, type MaterialRow } from '@/features/products/form'

const rows = defineModel<MaterialRow[]>({ required: true })
defineProps<{ errorFor: (field: string) => string | undefined; disabled?: boolean }>()
const { t, n } = useI18n()

const total = computed(() => totalBp(rows.value.map((r) => r.percent)))
const state = computed(() => compositionState(total.value, rows.value.length))
const remaining = computed(() => FULL - total.value)
const tone = computed(
  () => ({ empty: 'text-muted', under: 'text-warning', exact: 'text-accent-strong', over: 'text-danger' })[state.value],
)
const pct = (bp: number) => n(bp / 100, { maximumFractionDigits: 2 })

function add(): void {
  rows.value.push(emptyMaterial())
}
function remove(i: number): void {
  rows.value.splice(i, 1)
}
function fillRemainder(i: number): void {
  const row = rows.value[i]
  if (!row) return
  const others = totalBp(rows.value.filter((_, j) => j !== i).map((r) => r.percent))
  if (others < FULL) row.percent = String((FULL - others) / 100)
}
</script>

<template>
  <div>
    <div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
      <p class="text-sm text-muted">{{ t('composition.help') }}</p>
      <p class="text-lg font-semibold" :class="tone" aria-live="polite" data-testid="composition-total">
        {{ t('composition.total', { total: pct(total) }) }}
        <span class="ml-1 text-sm font-normal">
          <template v-if="state === 'exact'">✓ {{ t('composition.exact') }}</template>
          <template v-else-if="state === 'under'">{{ t('composition.under', { rest: pct(remaining) }) }}</template>
          <template v-else-if="state === 'over'">{{ t('composition.over', { extra: pct(-remaining) }) }}</template>
        </span>
      </p>
    </div>
    <div class="h-2 overflow-hidden rounded bg-surface" aria-hidden="true">
      <div
        class="h-full transition-all"
        :class="state === 'over' ? 'bg-danger' : state === 'exact' ? 'bg-accent' : 'bg-warning'"
        :style="{ width: `${Math.min(100, total / 100)}%` }"
      />
    </div>
    <ol class="mt-4 space-y-3">
      <li v-for="(row, i) in rows" :key="i" class="rounded-md border border-brand/10 p-3">
        <fieldset :disabled="disabled" class="grid gap-3 sm:grid-cols-12">
          <legend class="sr-only">{{ t('composition.row', { n: i + 1 }) }}</legend>
          <div class="sm:col-span-4">
            <label :for="`m-name-${i}`" class="tp-label">{{ t('composition.name') }}</label>
            <input :id="`m-name-${i}`" v-model="row.materialName" class="tp-input" maxlength="120"
              :aria-invalid="!!errorFor(`materials.${i}.materialName`)" />
            <p v-if="errorFor(`materials.${i}.materialName`)" class="tp-error">{{ errorFor(`materials.${i}.materialName`) }}</p>
          </div>
          <div class="sm:col-span-2">
            <label :for="`m-pct-${i}`" class="tp-label">{{ t('composition.percent') }}</label>
            <input :id="`m-pct-${i}`" v-model="row.percent" class="tp-input" inputmode="decimal"
              :aria-invalid="!!errorFor(`materials.${i}.percent`)" />
            <p v-if="errorFor(`materials.${i}.percent`)" class="tp-error">{{ errorFor(`materials.${i}.percent`) }}</p>
          </div>
          <div class="sm:col-span-2">
            <label :for="`m-rec-${i}`" class="tp-label">{{ t('composition.recycled') }}</label>
            <input :id="`m-rec-${i}`" v-model="row.recycledPercent" class="tp-input" inputmode="decimal"
              :aria-invalid="!!errorFor(`materials.${i}.recycledPercent`)" :aria-describedby="`m-rec-h-${i}`" />
            <p :id="`m-rec-h-${i}`" class="tp-hint">{{ t('composition.recycledHint') }}</p>
          </div>
          <div class="sm:col-span-2">
            <label :for="`m-origin-${i}`" class="tp-label">{{ t('composition.origin') }}</label>
            <input :id="`m-origin-${i}`" v-model="row.originCountry" class="tp-input uppercase" maxlength="2"
              :aria-invalid="!!errorFor(`materials.${i}.originCountry`)" />
          </div>
          <div class="sm:col-span-2">
            <!-- Spacer the height of a label, so the buttons line up with the inputs, not with the hints below them -->
            <span class="tp-label hidden select-none sm:block" aria-hidden="true">&nbsp;</span>
            <div class="flex gap-2">
            <button type="button" class="tp-btn-secondary px-2 text-sm" :disabled="state === 'exact' || state === 'over'"
              @click="fillRemainder(i)">{{ t('composition.fill') }}</button>
            <button type="button" class="tp-btn-danger px-2 text-sm" :aria-label="t('composition.remove', { n: i + 1 })"
              @click="remove(i)">✕</button>
            </div>
          </div>
        </fieldset>
      </li>
    </ol>
    <button type="button" class="tp-btn-secondary mt-3" :disabled="disabled || rows.length >= 30" @click="add">
      + {{ t('composition.add') }}
    </button>
  </div>
</template>
