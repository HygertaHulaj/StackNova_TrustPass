<script setup lang="ts">
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { shortHash } from '@/features/passport/display'
import { api, ApiError, publicApi } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{ productId: string; draftRevision: number; ready: boolean; hasUnsavedChanges: boolean; archived: boolean }>()
const { t } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const queryClient = useQueryClient()

const state = useQuery({
  queryKey: computed(() => ['publication', props.productId]),
  queryFn: () => api.publication(props.productId),
  // Poll only while a job is queued or running; never show success before the worker reports SUCCEEDED
  refetchInterval: (q) => (['QUEUED', 'PROCESSING'].includes(q.state.data?.activeJob?.status ?? '') ? 1500 : false),
})
const s = computed(() => state.data.value)
const active = computed(() => s.value?.activeJob ?? null)
const last = computed(() => s.value?.lastJob ?? null)
const running = computed(() => active.value?.status === 'QUEUED' || active.value?.status === 'PROCESSING')
const nextVersion = computed(() => (s.value?.passport?.currentVersion ?? 0) + 1)
const busy = ref(false)
const error = ref<string | null>(null)

// Any saved edit or new event changes the revision: re-read whether there is something to publish
watch(
  () => props.draftRevision,
  () => void state.refetch(),
)

// A job just finished: refresh everything that shows publication data
watch(
  () => last.value?.status,
  (now, before) => {
    if (before && now !== before) {
      void queryClient.invalidateQueries({ queryKey: ['products'] })
      // events now carry the version they were first published in ("not published yet" → "in version n")
      void queryClient.invalidateQueries({ queryKey: ['events', props.productId] })
      void queryClient.invalidateQueries({ queryKey: ['evidence', props.productId] })
    }
  },
)

const blockedReason = computed(() => {
  if (!auth.canPublish) return 'publish.blocked.role'
  if (s.value?.passport?.status === 'REVOKED') return 'publish.blocked.revoked'
  if (props.archived) return 'publish.blocked.archived'
  if (props.hasUnsavedChanges) return 'publish.blocked.unsaved'
  if (!props.ready) return 'publish.blocked.notReady'
  if (active.value) return 'publish.blocked.active'
  if (s.value && !s.value.hasUnpublishedChanges) return 'publish.blocked.noChanges'
  return null
})

function errorKey(e: unknown): string {
  const code = e instanceof ApiError ? e.problem.code : undefined
  const known = ['publication_in_progress', 'no_changes', 'not_ready', 'revision_conflict', 'reconcile_unavailable', 'passport_revoked', 'not_published']
  return code && known.includes(code) ? `publish.errors.${code}` : 'publish.errors.generic'
}

async function publish(): Promise<void> {
  if (!window.confirm(t('publish.confirm', { n: nextVersion.value }))) return
  busy.value = true
  error.value = null
  try {
    await api.publish(props.productId, props.draftRevision)
  } catch (e) {
    error.value = errorKey(e)
  } finally {
    busy.value = false
    await state.refetch()
  }
}

const revoked = computed(() => s.value?.passport?.status === 'REVOKED')
const canRevoke = computed(() => auth.canPublish && !!s.value?.passport?.currentVersion && !revoked.value && !active.value)
const revokeOpen = ref(false)
const revokeReason = ref('')

async function revoke(): Promise<void> {
  if (!window.confirm(t('revoke.confirm', { n: nextVersion.value }))) return
  busy.value = true
  error.value = null
  try {
    await api.revoke(props.productId, revokeReason.value)
    revokeOpen.value = false
    revokeReason.value = ''
  } catch (e) {
    error.value = errorKey(e)
  } finally {
    busy.value = false
    await state.refetch()
  }
}

async function reconcile(): Promise<void> {
  if (!active.value) return
  busy.value = true
  error.value = null
  try {
    await api.reconcile(active.value.id)
  } catch (e) {
    error.value = errorKey(e)
  } finally {
    busy.value = false
    await state.refetch()
  }
}
</script>

<template>
  <section class="rounded-md border border-brand/15 p-4" aria-labelledby="publish-title">
    <h2 id="publish-title" class="text-lg font-semibold text-brand-ink">{{ t('publish.title') }}</h2>
    <p v-if="state.isPending.value" class="mt-2 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="state.isError.value" class="mt-2 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <template v-else-if="s">
      <div>
        <p v-if="running" class="mt-3 flex items-center gap-2 rounded-md bg-surface p-3 text-brand-ink" role="status" data-testid="publish-status">
          <span class="inline-block h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-brand border-t-transparent" aria-hidden="true" />
          {{ t(`publish.job.${active?.status}`, { n: active?.passportVersion }) }}
        </p>
        <div v-else-if="active?.status === 'UNKNOWN'" class="mt-3 rounded-md bg-warning/10 p-3 text-sm text-warning" role="alert">
          <p class="font-medium">{{ t('publish.unknown.title') }}</p>
          <p class="mt-1">{{ t('publish.unknown.body') }}</p>
          <button v-if="auth.canPublish" type="button" class="tp-btn-secondary mt-2" :disabled="busy" @click="reconcile">
            {{ t('publish.unknown.check') }}
          </button>
        </div>
        <p v-else-if="last?.status === 'FAILED'" class="mt-3 rounded-md bg-danger/10 p-3 text-sm text-danger" role="alert">
          {{ t('publish.failed', { n: last.passportVersion }) }}
          <span class="block">{{ $te(`publish.codes.${last.errorCode}`) ? t(`publish.codes.${last.errorCode}`) : last.errorCode }}</span>
        </p>
        <p v-else-if="revoked" class="mt-3 rounded-md bg-danger/10 p-3 text-sm text-danger" role="status" data-testid="revoked-status">
          {{ t('revoke.done', { n: s.passport?.currentVersion }) }}
        </p>
        <p v-else-if="last?.status === 'SUCCEEDED'" class="mt-3 rounded-md bg-accent-strong/10 p-3 text-sm text-accent-strong" role="status">
          ✓ {{ t('publish.succeeded', { n: last.passportVersion }) }}
        </p>
      </div>
      <p v-if="error" class="mt-3 text-sm text-danger" role="alert">{{ t(error) }}</p>

      <div class="mt-4 flex flex-wrap items-center gap-3">
        <button type="button" class="tp-btn-primary" :disabled="busy || !!blockedReason" @click="publish">
          {{ s.passport?.currentVersion ? t('publish.updateButton', { n: nextVersion }) : t('publish.button') }}
        </button>
        <span v-if="blockedReason && !running" class="text-sm text-muted">{{ t(blockedReason) }}</span>
      </div>
      <p class="tp-hint">{{ t('publish.explain') }}</p>

      <div v-if="s.passport?.currentVersion" class="mt-6 grid gap-6 md:grid-cols-[auto_1fr]">
        <figure class="text-center">
          <img :src="publicApi.qrUrl(s.passport.publicId, 'svg')" :alt="t('publish.qrAlt', { id: s.passport.publicId })" class="mx-auto h-40 w-40" />
          <figcaption class="mt-1 font-mono text-xs">{{ s.passport.publicId }}</figcaption>
          <div class="mt-2 flex justify-center gap-3 text-sm">
            <a :href="publicApi.qrUrl(s.passport.publicId, 'png')" :download="`${s.passport.publicId}.png`" class="tp-link px-1">PNG</a>
            <a :href="publicApi.qrUrl(s.passport.publicId, 'svg')" :download="`${s.passport.publicId}.svg`" class="tp-link px-1">SVG</a>
          </div>
        </figure>
        <div class="min-w-0">
          <a :href="s.passport.publicUrl" target="_blank" rel="noopener" class="tp-link">{{ t('publish.openPublic') }} ↗</a>
          <p v-if="s.hasUnpublishedChanges" class="mt-2 text-sm text-warning">{{ t('publish.pendingChanges') }}</p>
          <h3 class="mt-4 text-sm font-semibold text-brand-ink">{{ t('publish.history') }}</h3>
          <div class="mt-2 overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="text-muted">
              <tr>
                <th scope="col" class="py-1 pr-3 font-medium">{{ t('publish.version') }}</th>
                <th scope="col" class="py-1 pr-3 font-medium">{{ t('publish.date') }}</th>
                <th scope="col" class="py-1 pr-3 font-medium">{{ t('publish.checksum') }}</th>
                <th scope="col" class="hidden py-1 font-medium sm:table-cell">{{ t('publish.onchainIndex') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="v in s.versions" :key="v.passportVersion" class="border-t border-brand/5">
                <td class="py-1 pr-3">v{{ v.passportVersion }}</td>
                <td class="py-1 pr-3">{{ fd(v.publishedAt, 'short') }}</td>
                <td class="py-1 pr-3 font-mono text-xs" :title="v.checksum">{{ shortHash(v.checksum) }}</td>
                <td class="hidden py-1 sm:table-cell">{{ v.onchainIndex }}</td>
              </tr>
            </tbody>
          </table>
          </div>
          <p class="mt-2 break-all font-mono text-xs text-muted">TAR: {{ s.passport.tarId }}</p>
          <div v-if="canRevoke" class="mt-4 border-t border-brand/10 pt-3">
            <button type="button" class="tp-btn-danger" :aria-expanded="revokeOpen" aria-controls="revoke-box" @click="revokeOpen = !revokeOpen">
              {{ t('revoke.button') }}
            </button>
            <form v-show="revokeOpen" id="revoke-box" class="mt-3 space-y-2" @submit.prevent="revoke">
              <label for="revoke-reason" class="tp-label">{{ t('revoke.reason') }}</label>
              <input id="revoke-reason" v-model="revokeReason" class="tp-input" minlength="3" maxlength="500" required />
              <p class="tp-hint">{{ t('revoke.explain') }}</p>
              <button type="submit" class="tp-btn-danger" :disabled="busy || revokeReason.trim().length < 3">
                {{ t('revoke.submit', { n: nextVersion }) }}
              </button>
            </form>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>
