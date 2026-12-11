<script setup lang="ts">
import { Check, Loader2 } from 'lucide-vue-next'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

/**
 * The four things the backend does for every check (app/integrations/compellio verification):
 * read the anchored document, hash its RFC 8785 form, read getChecksum from the contract, compare.
 * The backend answers in one request, so the steps are paced in the browser to make them readable;
 * the result shown is always the real backend result. With reduced motion there is no pacing.
 */
const props = defineProps<{ busy: boolean; contract?: string | null; index?: number | null }>()
const emit = defineEmits<{ finished: [value: boolean] }>()
const { t } = useI18n()

const STEPS = ['read', 'hash', 'chain', 'compare'] as const
const STEP_MS = 420
const reduced = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
const reached = ref(reduced ? STEPS.length : 0)
let timer: ReturnType<typeof setInterval> | undefined

function stop(): void {
  if (timer) clearInterval(timer)
  timer = undefined
}
function start(): void {
  stop()
  if (reduced) {
    reached.value = STEPS.length
    return
  }
  reached.value = 0
  timer = setInterval(() => {
    // Hold on the last step until the backend has answered
    if (reached.value < STEPS.length - 1 || !props.busy) reached.value++
    if (reached.value >= STEPS.length) stop()
  }, STEP_MS)
}
watch(
  () => props.busy,
  (b, prev) => {
    if (b) start()
    else if (prev === undefined) reached.value = STEPS.length // mounted with a result already loaded: show it at once
  },
  { immediate: true },
)
onBeforeUnmount(stop)
const finished = computed(() => reached.value >= STEPS.length && !props.busy)
watch(finished, (f) => emit('finished', f), { immediate: true })
</script>

<template>
  <ol class="space-y-2" :aria-busy="!finished" data-testid="verify-steps">
    <li v-for="(s, i) in STEPS" :key="s" class="flex items-start gap-3 text-sm transition-opacity duration-300" :class="i <= reached ? 'opacity-100' : 'opacity-40'">
      <span class="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full"
        :class="i < reached ? 'bg-accent-strong text-white' : i === reached && !finished ? 'bg-brand/10 text-brand' : 'bg-surface text-muted'">
        <Check v-if="i < reached" class="h-3.5 w-3.5" aria-hidden="true" />
        <Loader2 v-else-if="i === reached && !finished" class="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
      </span>
      <span>
        {{ t(`verify.steps.${s}`) }}
        <span v-if="s === 'chain' && contract" class="block break-all font-mono text-xs text-muted">{{ contract }} · getChecksum({{ index }})</span>
      </span>
    </li>
  </ol>
</template>
