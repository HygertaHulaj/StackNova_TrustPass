<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { shortHash } from '@/features/passport/display'
import { EVIDENCE_TYPES, MAX_EVIDENCE_BYTES, expiryState, toBase64, type EvidenceType } from '@/features/passport/evidence'
import { api, ApiError } from '@/services/api'

const props = defineProps<{ productId: string; draftRevision: number; canWrite: boolean }>()
const emit = defineEmits<{ changed: [] }>()
const { t } = useI18n()
const { fd } = useDates()

const list = useQuery({ queryKey: computed(() => ['evidence', props.productId]), queryFn: () => api.evidence(props.productId) })

const type = ref<EvidenceType>('CERTIFICATE')
const title = ref('')
const issuer = ref('')
const number = ref('')
const issueDate = ref('')
const expiryDate = ref('')
const visibility = ref<'PUBLIC' | 'PRIVATE'>('PUBLIC')
const file = ref<File | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const busy = ref(false)
const error = ref<string | null>(null)

function pick(e: Event): void {
  error.value = null
  const f = (e.target as HTMLInputElement).files?.[0] ?? null
  if (f && f.size > MAX_EVIDENCE_BYTES) {
    error.value = 'evidence.errors.evidence_too_large'
    file.value = null
    return
  }
  file.value = f
}

function messageFor(e: unknown): string {
  const code = e instanceof ApiError ? e.problem.code : undefined
  if (code === 'revision_conflict') return 'editor.errors.conflict'
  const known = ['evidence_duplicate', 'evidence_too_large', 'evidence_unsupported_type', 'evidence_invalid_file', 'evidence_published']
  if (code && known.includes(code)) return `evidence.errors.${code}`
  if (e instanceof ApiError && e.problem.status === 422) return 'evidence.errors.invalid'
  return 'editor.errors.generic'
}

async function add(): Promise<void> {
  if (!file.value) return
  busy.value = true
  error.value = null
  try {
    await api.addEvidence(props.productId, {
      expectedRevision: props.draftRevision,
      documentType: type.value,
      title: title.value,
      issuer: issuer.value,
      certificateNumber: number.value || null,
      issueDate: issueDate.value || null,
      expiryDate: expiryDate.value || null,
      visibility: visibility.value,
      fileName: file.value.name.slice(0, 200),
      contentBase64: toBase64(await file.value.arrayBuffer()),
    })
    title.value = issuer.value = number.value = issueDate.value = expiryDate.value = ''
    file.value = null
    if (fileInput.value) fileInput.value.value = ''
    await list.refetch()
    emit('changed')
  } catch (e) {
    error.value = messageFor(e)
  } finally {
    busy.value = false
  }
}

async function remove(id: string): Promise<void> {
  if (!window.confirm(t('evidence.confirmDelete'))) return
  error.value = null
  try {
    await api.deleteEvidence(props.productId, id, props.draftRevision)
    await list.refetch()
    emit('changed')
  } catch (e) {
    error.value = messageFor(e)
  }
}
</script>

<template>
  <section class="rounded-md border border-brand/15 p-4" aria-labelledby="evidence-title">
    <h2 id="evidence-title" class="text-lg font-semibold text-brand-ink">{{ t('evidence.title') }}</h2>
    <p class="tp-hint">{{ t('evidence.help') }}</p>
    <p v-if="error" class="mt-2 text-sm text-danger" role="alert">{{ t(error) }}</p>

    <ul v-if="list.data.value?.length" class="mt-3 divide-y divide-brand/5">
      <li v-for="d in list.data.value" :key="d.id" class="py-2 text-sm">
        <div class="flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <span class="font-medium">{{ d.title }}</span>
          <span class="text-muted">{{ t(`evidence.types.${d.documentType}`) }} · {{ d.issuer }}</span>
          <span v-if="d.certificateNumber" class="font-mono text-xs">{{ d.certificateNumber }}</span>
          <span v-if="expiryState(d.expiryDate) === 'expired'" class="rounded bg-danger/10 px-2 text-xs text-danger">{{ t('evidence.expired') }}</span>
        </div>
        <div class="mt-1 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-xs text-muted">
          <span v-if="d.issueDate || d.expiryDate">{{ d.issueDate ? fd(d.issueDate, 'date') : '—' }} → {{ d.expiryDate ? fd(d.expiryDate, 'date') : '—' }}</span>
          <span>{{ t(`evidence.visibility.${d.visibility}`) }}</span>
          <span class="font-mono" :title="d.sha256">SHA-256 {{ shortHash(d.sha256) }}</span>
          <span class="rounded bg-surface px-2" :class="d.firstPublishedVersion ? 'text-accent-strong' : 'text-warning'">
            {{ d.visibility === 'PRIVATE' ? t('evidence.neverPublic')
              : d.firstPublishedVersion ? t('events.publishedIn', { n: d.firstPublishedVersion }) : t('events.notPublished') }}
          </span>
          <a :href="api.evidenceFileUrl(productId, d.id)" class="tp-link px-1">{{ t('evidence.download') }}</a>
          <button v-if="canWrite && !d.firstPublishedVersion" type="button" class="inline-flex min-h-6 items-center px-1 text-danger underline" @click="remove(d.id)">
            {{ t('events.delete') }}
          </button>
        </div>
      </li>
    </ul>
    <p v-else-if="list.data.value" class="mt-3 text-sm text-muted">{{ t('evidence.none') }}</p>

    <form v-if="canWrite" class="mt-4 grid gap-3 md:grid-cols-2" @submit.prevent="add">
      <div>
        <label for="evd-type" class="tp-label">{{ t('evidence.type') }}</label>
        <select id="evd-type" v-model="type" class="tp-input">
          <option v-for="x in EVIDENCE_TYPES" :key="x" :value="x">{{ t(`evidence.types.${x}`) }}</option>
        </select>
      </div>
      <div>
        <label for="evd-title" class="tp-label">{{ t('evidence.docTitle') }}</label>
        <input id="evd-title" v-model="title" class="tp-input" maxlength="200" required />
      </div>
      <div>
        <label for="evd-issuer" class="tp-label">{{ t('evidence.issuer') }}</label>
        <input id="evd-issuer" v-model="issuer" class="tp-input" maxlength="200" required />
      </div>
      <div>
        <label for="evd-number" class="tp-label">{{ t('evidence.number') }}</label>
        <input id="evd-number" v-model="number" class="tp-input" maxlength="100" />
      </div>
      <div>
        <label for="evd-issued" class="tp-label">{{ t('evidence.issueDate') }}</label>
        <input id="evd-issued" v-model="issueDate" type="date" class="tp-input" />
      </div>
      <div>
        <label for="evd-expires" class="tp-label">{{ t('evidence.expiryDate') }}</label>
        <input id="evd-expires" v-model="expiryDate" type="date" class="tp-input" :min="issueDate || undefined" />
      </div>
      <fieldset class="md:col-span-2">
        <legend class="tp-label">{{ t('evidence.visibilityLabel') }}</legend>
        <div class="flex flex-wrap gap-4">
          <label v-for="v in ['PUBLIC', 'PRIVATE'] as const" :key="v" class="inline-flex min-h-6 items-center gap-2">
            <input v-model="visibility" type="radio" name="evd-visibility" :value="v" />
            {{ t(`evidence.visibility.${v}`) }}
          </label>
        </div>
        <p class="tp-hint">{{ t('evidence.visibilityHelp') }}</p>
      </fieldset>
      <div class="md:col-span-2">
        <label for="evd-file" class="tp-label">{{ t('evidence.file') }}</label>
        <input id="evd-file" ref="fileInput" type="file" accept="application/pdf,image/png,image/jpeg" class="tp-input" required @change="pick" />
        <p class="tp-hint">{{ t('evidence.fileHelp') }}</p>
      </div>
      <div class="md:col-span-2">
        <button type="submit" class="tp-btn-secondary" :disabled="busy || !file || !title.trim() || !issuer.trim()">+ {{ t('evidence.add') }}</button>
      </div>
    </form>
    <p class="mt-3 text-xs text-muted">{{ t('evidence.selfDeclared') }}</p>
  </section>
</template>
