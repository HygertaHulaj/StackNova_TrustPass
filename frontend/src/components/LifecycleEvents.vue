<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { api, ApiError, type LifecycleEventIn } from '@/services/api'

const props = defineProps<{ productId: string; draftRevision: number; canWrite: boolean }>()
const emit = defineEmits<{ changed: [] }>()
const { t, locale } = useI18n()
const { fd } = useDates()
const TYPES = ['MANUFACTURED', 'INSPECTED', 'REPAIRED', 'MAINTAINED', 'RECYCLED'] as const

const list = useQuery({ queryKey: computed(() => ['events', props.productId]), queryFn: () => api.events(props.productId) })
const type = ref<LifecycleEventIn['type']>('REPAIRED')
const when = ref(new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16))
const descSq = ref('')
const descEn = ref('')
const busy = ref(false)
const error = ref<string | null>(null)

function messageFor(e: unknown): string {
  if (e instanceof ApiError && e.problem.code === 'revision_conflict') return 'editor.errors.conflict'
  if (e instanceof ApiError && e.problem.status === 422) return 'events.invalid'
  return 'editor.errors.generic'
}

async function add(): Promise<void> {
  busy.value = true
  error.value = null
  try {
    await api.addEvent(props.productId, {
      expectedRevision: props.draftRevision, type: type.value, occurredAt: new Date(when.value).toISOString(),
      descriptionSq: descSq.value || null, descriptionEn: descEn.value || null,
    })
    descSq.value = ''
    descEn.value = ''
    await list.refetch()
    emit('changed')
  } catch (e) {
    error.value = messageFor(e)
  } finally {
    busy.value = false
  }
}

async function remove(id: string): Promise<void> {
  if (!window.confirm(t('events.confirmDelete'))) return
  try {
    await api.deleteEvent(props.productId, id, props.draftRevision)
    await list.refetch()
    emit('changed')
  } catch (e) {
    error.value = messageFor(e)
  }
}
</script>

<template>
  <section class="rounded-md border border-brand/15 p-4" aria-labelledby="events-title">
    <h2 id="events-title" class="text-lg font-semibold text-brand-ink">{{ t('events.title') }}</h2>
    <p class="tp-hint">{{ t('events.help') }}</p>
    <p v-if="error" class="mt-2 text-sm text-danger" role="alert">{{ t(error) }}</p>
    <ol v-if="list.data.value?.length" class="mt-3 space-y-2">
      <li v-for="e in list.data.value" :key="e.id" class="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm">
        <span class="font-medium">{{ t(`events.types.${e.type}`) }}</span>
        <span class="text-muted">{{ fd(e.occurredAt, 'short') }}</span>
        <span>{{ (locale === 'sq' ? e.descriptionSq ?? e.descriptionEn : e.descriptionEn ?? e.descriptionSq) ?? '' }}</span>
        <span class="rounded bg-surface px-2 text-xs" :class="e.firstPublishedVersion ? 'text-accent-strong' : 'text-warning'">
          {{ e.firstPublishedVersion ? t('events.publishedIn', { n: e.firstPublishedVersion }) : t('events.notPublished') }}
        </span>
        <button v-if="canWrite && !e.firstPublishedVersion" type="button" class="inline-flex min-h-6 items-center px-1 text-sm text-danger underline" @click="remove(e.id)">
          {{ t('events.delete') }}
        </button>
      </li>
    </ol>
    <p v-else-if="list.data.value" class="mt-3 text-sm text-muted">{{ t('events.none') }}</p>

    <form v-if="canWrite" class="mt-4 grid gap-3 md:grid-cols-2" @submit.prevent="add">
      <div>
        <label for="ev-type" class="tp-label">{{ t('events.type') }}</label>
        <select id="ev-type" v-model="type" class="tp-input">
          <option v-for="x in TYPES" :key="x" :value="x">{{ t(`events.types.${x}`) }}</option>
        </select>
      </div>
      <div>
        <label for="ev-when" class="tp-label">{{ t('events.when') }}</label>
        <input id="ev-when" v-model="when" type="datetime-local" class="tp-input" required />
      </div>
      <div>
        <label for="ev-sq" class="tp-label">{{ t('events.description', { lang: 'Shqip' }) }}</label>
        <input id="ev-sq" v-model="descSq" class="tp-input" maxlength="4000" lang="sq" />
      </div>
      <div>
        <label for="ev-en" class="tp-label">{{ t('events.description', { lang: 'English' }) }}</label>
        <input id="ev-en" v-model="descEn" class="tp-input" maxlength="4000" lang="en" />
      </div>
      <div class="md:col-span-2">
        <button type="submit" class="tp-btn-secondary" :disabled="busy || !when">+ {{ t('events.add') }}</button>
      </div>
    </form>
  </section>
</template>
