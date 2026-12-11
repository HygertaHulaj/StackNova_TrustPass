<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

/** Shows the two fingerprints one above the other, in groups of 8 characters; differing characters are marked. */
const props = defineProps<{ calculated: string; onchain: string | null | undefined }>()
const { t } = useI18n()

const equal = computed(() => !!props.onchain && props.onchain.toLowerCase() === props.calculated.toLowerCase())
type Chunk = { text: string; diff: boolean[] }
function chunks(value: string, other: string | null | undefined): Chunk[] {
  const out: Chunk[] = []
  for (let i = 0; i < value.length; i += 8) {
    const text = value.slice(i, i + 8)
    out.push({ text, diff: [...text].map((c, j) => !!other && other[i + j]?.toLowerCase() !== c.toLowerCase()) })
  }
  return out
}
const rows = computed(() => [
  { key: 'calculated', value: props.calculated, parts: chunks(props.calculated, props.onchain) },
  ...(props.onchain ? [{ key: 'onchain', value: props.onchain, parts: chunks(props.onchain, props.calculated) }] : []),
])
</script>

<template>
  <div class="rounded-md border border-brand/10 bg-white p-3" data-testid="hash-compare">
    <div v-for="(r, idx) in rows" :key="r.key" :class="idx ? 'mt-3' : ''">
      <p class="text-xs font-medium text-muted">{{ t(`verify.compare.${r.key}`) }}</p>
      <p class="mt-1 flex flex-wrap gap-x-1.5 font-mono text-xs leading-5 text-ink sm:text-sm" :aria-label="r.value">
        <span v-for="(c, i) in r.parts" :key="i" aria-hidden="true">
          <span v-for="(ch, j) in c.text" :key="j" :class="c.diff[j] ? 'rounded-sm bg-danger/15 font-semibold text-danger' : ''">{{ ch }}</span>
        </span>
      </p>
    </div>
    <p v-if="onchain" class="mt-3 flex items-center gap-2 text-sm font-semibold" :class="equal ? 'text-accent-strong' : 'text-danger'">
      <span class="inline-flex h-6 w-6 items-center justify-center rounded-full text-white" :class="equal ? 'bg-accent-strong' : 'bg-danger'" aria-hidden="true">{{ equal ? '=' : '≠' }}</span>
      {{ equal ? t('verify.compare.equal') : t('verify.compare.different') }}
    </p>
  </div>
</template>
