<script setup lang="ts">
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { AlertTriangle, ArrowLeft, ArrowRight, Check } from 'lucide-vue-next'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import CompositionEditor from '@/components/CompositionEditor.vue'
import FormField from '@/components/FormField.vue'
import EvidenceDocuments from '@/components/EvidenceDocuments.vue'
import LifecycleEvents from '@/components/LifecycleEvents.vue'
import PublishPanel from '@/components/PublishPanel.vue'
import {
  dirtySections, emptyForm, FURNITURE_TYPES, fromProduct, GRANULARITIES, LANGS, toCreate, toFields, toMaterials,
  toTranslation, validate, type ProductForm,
} from '@/features/products/form'
import { api, ApiError, type ProductOut } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{ id?: string }>()
const { t } = useI18n()
const { fd } = useDates()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const queryClient = useQueryClient()

const STEPS = ['identity', 'origin', 'composition', 'circularity', 'review'] as const
const step = ref(Math.min(Math.max(Number(route.query.step) || 0, 0), STEPS.length - 1))
watch(step, (s) => void router.replace({ query: { ...route.query, step: String(s) } }))

const form = ref<ProductForm>(emptyForm())
const saved = ref<ProductOut | null>(null)
const savedForm = computed(() => (saved.value ? fromProduct(saved.value) : null))
const loading = ref(false)
const loadFailed = ref(false)
const saving = ref(false)
const savedAt = ref<Date | null>(null)
const showErrors = ref(false)
const serverError = ref<{ key: string; details: string[] } | null>(null)

const isNew = computed(() => !props.id)
// Same query as PublishPanel (shared cache): lets the header say what is public and what is still draft
const publication = useQuery({
  queryKey: computed(() => ['publication', saved.value?.id ?? '']),
  queryFn: () => api.publication(saved.value!.id),
  enabled: computed(() => !!saved.value),
})
const pubBadge = computed(() => {
  const s = publication.data.value
  if (!s) return null
  if (s.activeJob && ['QUEUED', 'PROCESSING'].includes(s.activeJob.status)) return { tone: 'info', text: t('editor.publishing') }
  if (!s.passport?.currentVersion) return { tone: 'muted', text: t('editor.neverPublished') }
  if (s.passport.status === 'REVOKED') return { tone: 'bad', text: t('editor.revokedBadge', { n: s.passport.currentVersion }) }
  const base = t('editor.publishedBadge', { n: s.passport.currentVersion })
  return s.hasUnpublishedChanges ? { tone: 'warn', text: `${base} · ${t('editor.unpublishedChanges')}` } : { tone: 'ok', text: base }
})
const readOnly = computed(() => !auth.canWrite || saved.value?.status === 'ARCHIVED')
const clientErrors = computed(() => validate(form.value))
const dirty = computed(() => dirtySections(form.value, savedForm.value))
const hasChanges = computed(() => (isNew.value ? true : dirty.value.length > 0))

function errorFor(field: string): string | undefined {
  if (!showErrors.value) return undefined
  const e = clientErrors.value.find((x) => x.field === field)
  return e ? t(`validation.${e.key}`) : undefined
}

const FIELD_STEP: [RegExp, number][] = [
  [/^(originCountry|manufacturedOn|facility)/, 1],
  [/^materials/, 2],
  [/^(warranty|spareParts|translations\.(repair|recycling|care))/, 3],
  [/^status/, 4],
]
const stepOf = (field: string) => FIELD_STEP.find(([re]) => re.test(field))?.[1] ?? 0

async function load(): Promise<void> {
  if (!props.id) return
  loading.value = true
  loadFailed.value = false
  try {
    saved.value = await api.getProduct(props.id)
    form.value = fromProduct(saved.value)
    serverError.value = null
  } catch {
    loadFailed.value = true
  } finally {
    loading.value = false
  }
}
onMounted(load)

/** After a lifecycle event changes the server revision: update it without touching the user's unsaved input. */
async function refreshSaved(): Promise<void> {
  if (!props.id) return
  saved.value = await api.getProduct(props.id)
  await queryClient.invalidateQueries({ queryKey: ['readiness', props.id] })
}
// The same component instance serves new → created → other product; reload only when the id really changes.
watch(
  () => props.id,
  (id) => {
    if (id && id !== saved.value?.id) void load()
    if (!id) {
      saved.value = null
      form.value = emptyForm()
    }
  },
)

const readiness = useQuery({
  queryKey: computed(() => ['readiness', props.id, saved.value?.draftRevision]),
  queryFn: () => api.readiness(props.id as string),
  enabled: computed(() => !!props.id && !!saved.value),
})
// Step state for the stepper: a step with a readiness issue gets a warning mark, the others a check
const stepIssues = computed(() => {
  const set = new Set<number>()
  for (const i of readiness.data.value?.issues ?? []) set.add(stepOf(i.field))
  return set
})
function stepState(i: number): 'current' | 'issue' | 'done' | 'todo' {
  if (step.value === i) return 'current'
  if (isNew.value || !readiness.data.value || i === STEPS.length - 1) return 'todo'
  return stepIssues.value.has(i) ? 'issue' : 'done'
}
// Full class strings (not built at runtime) so Tailwind generates them
const DOT: Record<ReturnType<typeof stepState>, string> = {
  current: 'bg-brand text-white',
  done: 'bg-accent-strong text-white',
  issue: 'bg-warning text-white',
  todo: 'bg-surface text-muted ring-1 ring-brand/15',
}
const isRevoked = computed(() => publication.data.value?.passport?.status === 'REVOKED')

function mapError(e: unknown): { key: string; details: string[] } {
  if (!(e instanceof ApiError)) return { key: 'editor.errors.network', details: [] }
  const { code, status, errors } = e.problem
  if (code === 'revision_conflict') return { key: 'editor.errors.conflict', details: [] }
  if (code === 'duplicate_sku') return { key: 'editor.errors.duplicateSku', details: [] }
  if (code === 'product_archived') return { key: 'editor.errors.archived', details: [] }
  if (status === 403) return { key: 'editor.errors.forbidden', details: [] }
  if (status === 404) return { key: 'editor.errors.notFound', details: [] }
  if (status === 422)
    return { key: 'editor.errors.validation', details: (errors ?? []).map((x) => `${x.loc.slice(1).join('.')}: ${x.msg}`) }
  return { key: 'editor.errors.generic', details: e.problem.requestId ? [`Request ID: ${e.problem.requestId}`] : [] }
}

async function save(): Promise<void> {
  showErrors.value = true
  serverError.value = null
  if (clientErrors.value.length) {
    document.getElementById('error-summary')?.focus()
    return
  }
  saving.value = true
  try {
    if (isNew.value) {
      const created = await api.createProduct(toCreate(form.value))
      saved.value = created
      await router.replace({ name: 'product-edit', params: { id: created.id }, query: { step: String(step.value), created: '1' } })
    } else if (saved.value) {
      // Sequential on purpose: each call must carry the revision returned by the previous one.
      for (const section of dirty.value) {
        const id = saved.value.id
        const rev = saved.value.draftRevision
        if (section === 'fields') saved.value = await api.updateProduct(id, { ...toFields(form.value), expectedRevision: rev })
        else if (section === 'materials') saved.value = await api.putMaterials(id, rev, toMaterials(form.value))
        else saved.value = await api.putTranslation(id, section, rev, toTranslation(form.value.translations[section]))
      }
    }
    savedAt.value = new Date()
    showErrors.value = false
    await queryClient.invalidateQueries({ queryKey: ['products'] })
    await queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  } catch (e) {
    serverError.value = mapError(e)
  } finally {
    saving.value = false
  }
}

async function reloadDiscarding(): Promise<void> {
  if (window.confirm(t('editor.confirmReload'))) await load()
}

async function archive(): Promise<void> {
  if (!saved.value || !window.confirm(t('editor.confirmArchive'))) return
  try {
    await api.archiveProduct(saved.value.id)
    await queryClient.invalidateQueries({ queryKey: ['products'] })
    await queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    await load()
  } catch (e) {
    serverError.value = mapError(e)
  }
}

const unsaved = computed(() => !readOnly.value && !saving.value && (isNew.value ? form.value.sku.trim() !== '' : hasChanges.value))
onBeforeRouteLeave((to) => {
  if (to.name === 'product-edit' && isNew.value) return true // created → now editing it
  if (to.name === 'login') return true
  return unsaved.value ? window.confirm(t('editor.confirmLeave')) : true
})
const beforeUnload = (e: BeforeUnloadEvent) => {
  if (unsaved.value) e.preventDefault()
}
window.addEventListener('beforeunload', beforeUnload)
onBeforeUnmount(() => window.removeEventListener('beforeunload', beforeUnload))

const title = computed(() => {
  if (isNew.value) return t('products.new')
  const tr = form.value.translations
  return tr.sq.productName || tr.en.productName || form.value.sku || t('editor.untitled')
})
</script>

<template>
  <section class="mx-auto max-w-5xl">
    <RouterLink :to="{ name: 'products' }" class="inline-flex min-h-8 items-center text-sm text-accent-strong underline-offset-2 hover:underline">
      ← {{ t('nav.products') }}
    </RouterLink>

    <p v-if="loading" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <div v-else-if="loadFailed" class="mt-6 rounded-md bg-danger/10 p-4 text-danger" role="alert">
      {{ t('editor.loadFailed') }}
      <button type="button" class="ml-2 underline" @click="load">{{ t('common.retry') }}</button>
    </div>

    <template v-else>
      <div class="mt-2 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 class="text-2xl font-semibold text-brand-ink">{{ title }}</h1>
          <p v-if="saved" class="mt-1 text-sm text-muted">
            {{ t(`status.${saved.status}`) }} · {{ t('editor.revision', { rev: saved.draftRevision }) }} ·
            {{ t('editor.updated', { when: fd(saved.updatedAt, 'short') }) }}
          </p>
          <p v-if="pubBadge" class="mt-2 inline-block rounded px-2 py-0.5 text-sm font-medium" data-testid="publication-badge"
            :class="{ ok: 'bg-accent-strong/10 text-accent-strong', warn: 'bg-warning/10 text-warning', info: 'bg-brand/10 text-brand', bad: 'bg-danger/10 text-danger', muted: 'bg-surface text-muted' }[pubBadge.tone]">
            {{ pubBadge.text }}
          </p>
        </div>
        <div class="flex items-center gap-3">
          <span class="text-sm" :class="hasChanges && !readOnly ? 'text-warning' : 'text-muted'" aria-live="polite">
            <template v-if="saving">{{ t('editor.saving') }}</template>
            <template v-else-if="readOnly">{{ t('editor.readOnly') }}</template>
            <template v-else-if="hasChanges">{{ t('editor.unsaved') }}</template>
            <template v-else-if="savedAt || route.query.created">{{ t('editor.saved') }}</template>
          </span>
          <button v-if="!readOnly" type="button" class="tp-btn-primary" :disabled="saving || !hasChanges" @click="save">
            {{ t('editor.saveDraft') }}
          </button>
        </div>
      </div>

      <div v-if="serverError" class="mt-4 rounded-md bg-danger/10 p-4 text-danger" role="alert">
        <p>{{ t(serverError.key) }}</p>
        <ul v-if="serverError.details.length" class="mt-2 list-disc pl-5 text-sm">
          <li v-for="x in serverError.details" :key="x">{{ x }}</li>
        </ul>
        <button v-if="serverError.key === 'editor.errors.conflict'" type="button" class="tp-btn-secondary mt-3" @click="reloadDiscarding">
          {{ t('editor.reload') }}
        </button>
      </div>
      <div v-if="showErrors && clientErrors.length" id="error-summary" tabindex="-1" class="mt-4 rounded-md bg-danger/10 p-4 text-danger" role="alert">
        <p class="font-medium">{{ t('editor.fixErrors', { n: clientErrors.length }) }}</p>
        <ul class="mt-2 list-disc pl-5 text-sm">
          <li v-for="e in clientErrors" :key="e.field">
            <button type="button" class="underline" @click="step = stepOf(e.field)">
              {{ t(`editor.steps.${STEPS[stepOf(e.field)]}`) }}: {{ t(`validation.${e.key}`) }} ({{ e.field }})
            </button>
          </li>
        </ul>
      </div>

      <div v-if="isRevoked" class="mt-4 flex gap-3 rounded-md border border-danger/30 bg-danger/5 p-4 text-sm text-danger" role="note">
        <AlertTriangle class="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
        <p>{{ t('editor.revokedNote') }}</p>
      </div>

      <nav class="mt-6" :aria-label="t('editor.stepsLabel')">
        <!-- Phones: numbered dots + the current step's name -->
        <div class="sm:hidden">
          <ol class="flex items-center gap-2">
            <li v-for="(s, i) in STEPS" :key="s" class="flex flex-1 items-center gap-2 last:flex-none">
              <button type="button" class="tp-step-dot" :class="DOT[stepState(i)]" :aria-current="step === i ? 'step' : undefined"
                :aria-label="`${t('editor.stepN', { n: i + 1 })}: ${t(`editor.steps.${s}`)}`" @click="step = i">
                <Check v-if="stepState(i) === 'done'" class="h-4 w-4" aria-hidden="true" />
                <span v-else-if="stepState(i) === 'issue'" aria-hidden="true">!</span>
                <span v-else aria-hidden="true">{{ i + 1 }}</span>
              </button>
              <span v-if="i < STEPS.length - 1" class="h-0.5 flex-1 rounded bg-brand/15" aria-hidden="true" />
            </li>
          </ol>
          <p class="mt-3 text-sm text-muted">{{ t('editor.stepOf', { n: step + 1, total: STEPS.length }) }} · <span class="font-medium text-brand-ink">{{ t(`editor.steps.${STEPS[step]}`) }}</span></p>
        </div>
        <!-- Larger screens: equal-height tabs -->
        <ol class="hidden grid-cols-5 gap-2 sm:grid">
          <li v-for="(s, i) in STEPS" :key="s" class="flex">
            <button type="button" class="flex min-h-16 w-full items-center gap-3 rounded-lg border px-3 py-2 text-left text-sm transition-colors"
              :class="step === i ? 'border-brand bg-brand text-white shadow-sm' : 'border-brand/15 bg-white text-brand-ink hover:border-brand/40 hover:bg-surface'"
              :aria-current="step === i ? 'step' : undefined" @click="step = i">
              <span class="tp-step-dot shrink-0" :class="step === i ? 'bg-white text-brand' : DOT[stepState(i)]" aria-hidden="true">
                <Check v-if="stepState(i) === 'done'" class="h-4 w-4" />
                <template v-else-if="stepState(i) === 'issue'">!</template>
                <template v-else>{{ i + 1 }}</template>
              </span>
              <span class="min-w-0">
                <span class="block text-xs" :class="step === i ? 'text-white/80' : 'text-muted'">{{ t('editor.stepN', { n: i + 1 }) }}</span>
                <span class="line-clamp-2 font-medium leading-snug">{{ t(`editor.steps.${s}`) }}</span>
              </span>
            </button>
          </li>
        </ol>
      </nav>

      <form class="tp-card mt-4" novalidate @submit.prevent="save">
        <fieldset :disabled="readOnly" class="space-y-6">
          <legend class="sr-only">{{ t(`editor.steps.${STEPS[step]}`) }}</legend>

          <!-- 1 Identity -->
          <div v-show="step === 0" class="grid gap-4 md:grid-cols-2">
            <FormField v-for="lang in LANGS" :id="`name-${lang}`" :key="lang" :label="t('fields.productName', { lang: t(`language.${lang}`) })">
              <input :id="`name-${lang}`" v-model="form.translations[lang].productName" class="tp-input" maxlength="200" :lang="lang" :aria-describedby="`name-${lang}-msg`" />
            </FormField>
            <FormField id="sku" :label="t('fields.sku')" :hint="t('hints.sku')" :error="errorFor('sku')">
              <input id="sku" v-model="form.sku" class="tp-input font-mono" maxlength="64" required :aria-invalid="!!errorFor('sku')" aria-describedby="sku-msg" />
            </FormField>
            <FormField id="modelName" :label="t('fields.modelName')">
              <input id="modelName" v-model="form.modelName" class="tp-input" maxlength="200" />
            </FormField>
            <FormField id="granularity" :label="t('fields.granularity')" :hint="t(`hints.granularity.${form.granularity}`)">
              <select id="granularity" v-model="form.granularity" class="tp-input" aria-describedby="granularity-msg">
                <option v-for="g in GRANULARITIES" :key="g" :value="g">{{ t(`granularity.${g}`) }}</option>
              </select>
            </FormField>
            <FormField v-if="form.granularity === 'ITEM'" id="serialNumber" :label="t('fields.serialNumber')">
              <input id="serialNumber" v-model="form.serialNumber" class="tp-input font-mono" maxlength="64" />
            </FormField>
            <FormField v-if="form.granularity === 'BATCH'" id="batchNumber" :label="t('fields.batchNumber')">
              <input id="batchNumber" v-model="form.batchNumber" class="tp-input font-mono" maxlength="64" />
            </FormField>
            <FormField id="gtin" :label="t('fields.gtin')" :hint="t('hints.gtin')" :error="errorFor('gtin')">
              <input id="gtin" v-model="form.gtin" class="tp-input font-mono" inputmode="numeric" maxlength="14" :aria-invalid="!!errorFor('gtin')" aria-describedby="gtin-msg" />
            </FormField>
            <FormField id="furnitureType" :label="t('fields.furnitureType')">
              <select id="furnitureType" v-model="form.furnitureType" class="tp-input">
                <option value="">—</option>
                <option v-for="f in FURNITURE_TYPES" :key="f" :value="f">{{ t(`furniture.${f}`) }}</option>
              </select>
            </FormField>
            <fieldset class="md:col-span-2">
              <legend class="tp-label">{{ t('fields.dimensions') }}</legend>
              <div class="grid grid-cols-3 gap-3">
                <FormField v-for="k in (['widthMm', 'depthMm', 'heightMm'] as const)" :id="k" :key="k" :label="t(`fields.${k}`)" :error="errorFor(k)">
                  <input :id="k" v-model="form[k]" class="tp-input" inputmode="numeric" :aria-invalid="!!errorFor(k)" :aria-describedby="`${k}-msg`" />
                </FormField>
              </div>
            </fieldset>
            <FormField id="weightKg" :label="t('fields.weightKg')" :error="errorFor('weightKg')">
              <input id="weightKg" v-model="form.weightKg" class="tp-input" inputmode="decimal" :aria-invalid="!!errorFor('weightKg')" aria-describedby="weightKg-msg" />
            </FormField>
            <FormField id="woodSpecies" :label="t('fields.woodSpecies')" :hint="t('hints.woodSpecies')">
              <input id="woodSpecies" v-model="form.woodSpecies" class="tp-input" aria-describedby="woodSpecies-msg" />
            </FormField>
            <FormField v-for="lang in LANGS" :id="`desc-${lang}`" :key="`d-${lang}`" :label="t('fields.description', { lang: t(`language.${lang}`) })">
              <textarea :id="`desc-${lang}`" v-model="form.translations[lang].description" class="tp-input" rows="3" maxlength="4000" :lang="lang" />
            </FormField>
          </div>

          <!-- 2 Origin & facility -->
          <div v-show="step === 1" class="grid gap-4 md:grid-cols-2">
            <FormField id="originCountry" :label="t('fields.originCountry')" :hint="t('hints.country')" :error="errorFor('originCountry')">
              <input id="originCountry" v-model="form.originCountry" class="tp-input uppercase" maxlength="2" :aria-invalid="!!errorFor('originCountry')" aria-describedby="originCountry-msg" />
            </FormField>
            <FormField id="manufacturedOn" :label="t('fields.manufacturedOn')" :error="errorFor('manufacturedOn')">
              <input id="manufacturedOn" v-model="form.manufacturedOn" type="date" class="tp-input" :aria-invalid="!!errorFor('manufacturedOn')" aria-describedby="manufacturedOn-msg" />
            </FormField>
            <FormField id="facilityName" :label="t('fields.facilityName')">
              <input id="facilityName" v-model="form.facilityName" class="tp-input" maxlength="200" />
            </FormField>
            <FormField id="facilityCity" :label="t('fields.facilityCity')">
              <input id="facilityCity" v-model="form.facilityCity" class="tp-input" maxlength="100" />
            </FormField>
            <FormField id="facilityCountry" :label="t('fields.facilityCountry')" :hint="t('hints.country')" :error="errorFor('facilityCountry')">
              <input id="facilityCountry" v-model="form.facilityCountry" class="tp-input uppercase" maxlength="2" :aria-invalid="!!errorFor('facilityCountry')" aria-describedby="facilityCountry-msg" />
            </FormField>
          </div>

          <!-- 3 Composition -->
          <div v-show="step === 2">
            <p v-if="errorFor('materials')" class="tp-error mb-3" role="alert">{{ errorFor('materials') }}</p>
            <CompositionEditor v-model="form.materials" :error-for="errorFor" :disabled="readOnly" />
          </div>

          <!-- 4 Circularity & care -->
          <div v-show="step === 3" class="grid gap-4 md:grid-cols-2">
            <FormField id="warrantyMonths" :label="t('fields.warrantyMonths')" :error="errorFor('warrantyMonths')">
              <input id="warrantyMonths" v-model="form.warrantyMonths" class="tp-input" inputmode="numeric" :aria-invalid="!!errorFor('warrantyMonths')" aria-describedby="warrantyMonths-msg" />
            </FormField>
            <FormField id="sparePartsMonths" :label="t('fields.sparePartsMonths')" :error="errorFor('sparePartsMonths')">
              <input id="sparePartsMonths" v-model="form.sparePartsMonths" class="tp-input" inputmode="numeric" :aria-invalid="!!errorFor('sparePartsMonths')" aria-describedby="sparePartsMonths-msg" />
            </FormField>
            <FormField v-for="k in (['disassemblable', 'assemblyRequired'] as const)" :id="k" :key="k" :label="t(`fields.${k}`)">
              <select :id="k" v-model="form[k]" class="tp-input">
                <option value="">{{ t('common.notSpecified') }}</option>
                <option value="yes">{{ t('common.yes') }}</option>
                <option value="no">{{ t('common.no') }}</option>
              </select>
            </FormField>
            <FormField id="surfaceFinish" :label="t('fields.surfaceFinish')" class="md:col-span-2">
              <input id="surfaceFinish" v-model="form.surfaceFinish" class="tp-input" maxlength="120" />
            </FormField>
            <template v-for="k in (['careInstructions', 'repairInstructions', 'recyclingInstructions'] as const)" :key="k">
              <FormField v-for="lang in LANGS" :id="`${k}-${lang}`" :key="`${k}-${lang}`" :label="t(`fields.${k}`, { lang: t(`language.${lang}`) })">
                <textarea :id="`${k}-${lang}`" v-model="form.translations[lang][k]" class="tp-input" rows="3" maxlength="4000" :lang="lang" />
              </FormField>
            </template>
          </div>
        </fieldset>

        <!-- 5 Review -->
        <div v-show="step === 4">
          <p v-if="isNew" class="text-muted">{{ t('editor.reviewSaveFirst') }}</p>
          <template v-else>
            <p v-if="hasChanges && !readOnly" class="mb-3 rounded-md bg-warning/10 p-3 text-sm text-warning">{{ t('editor.reviewUnsaved') }}</p>
            <p v-if="readiness.isPending.value" class="text-muted" role="status">{{ t('common.loading') }}</p>
            <p v-else-if="readiness.isError.value" class="text-danger" role="alert">{{ t('common.loadFailed') }}</p>
            <div v-else-if="readiness.data.value?.ready" class="rounded-md bg-accent-strong/10 p-4 text-accent-strong">
              <p class="font-medium">✓ {{ t('editor.ready') }}</p>
            </div>
            <div v-else-if="readiness.data.value">
              <p class="font-medium text-brand-ink">{{ t('editor.notReady', { n: readiness.data.value.issues.length }) }}</p>
              <ul class="mt-3 space-y-2">
                <li v-for="i in readiness.data.value.issues" :key="i.field + i.code" class="flex flex-wrap items-baseline gap-2 text-sm">
                  <span class="text-warning">●</span>
                  <span>{{ $te(`readiness.${i.code}`) ? t(`readiness.${i.code}`) : i.message }}</span>
                  <span v-if="i.code === 'ATTRIBUTES_INVALID'" class="text-muted">({{ i.field }}: {{ i.message }})</span>
                  <button type="button" class="text-accent-strong underline" @click="step = stepOf(i.field)">
                    {{ t(`editor.steps.${STEPS[stepOf(i.field)]}`) }}
                  </button>
                </li>
              </ul>
            </div>
            <template v-if="saved">
              <LifecycleEvents class="mt-6" :product-id="saved.id" :draft-revision="saved.draftRevision"
                :can-write="auth.canWrite && saved.status === 'DRAFT'" @changed="refreshSaved" />
              <EvidenceDocuments class="mt-6" :product-id="saved.id" :draft-revision="saved.draftRevision"
                :can-write="auth.canWrite && saved.status === 'DRAFT'" @changed="refreshSaved" />
              <PublishPanel class="mt-6" :product-id="saved.id" :draft-revision="saved.draftRevision"
                :ready="!!readiness.data.value?.ready" :has-unsaved-changes="hasChanges" :archived="saved.status === 'ARCHIVED'" />
            </template>
            <div v-if="saved && saved.status === 'DRAFT' && auth.canWrite" class="mt-8 border-t border-brand/10 pt-4">
              <button type="button" class="tp-btn-danger" @click="archive">{{ t('editor.archive') }}</button>
              <p class="tp-hint">{{ t('editor.archiveHint') }}</p>
            </div>
          </template>
        </div>

        <div class="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-brand/10 pt-4">
          <button v-if="step > 0" type="button" class="tp-btn-secondary" @click="step--">
            <ArrowLeft class="h-4 w-4" aria-hidden="true" />{{ t(`editor.steps.${STEPS[step - 1]}`) }}
          </button>
          <span v-else />
          <button v-if="step < STEPS.length - 1" type="button" class="tp-btn-primary" @click="step++">
            {{ t('editor.nextStep', { step: t(`editor.steps.${STEPS[step + 1]}`) }) }}<ArrowRight class="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </form>
    </template>
  </section>
</template>
