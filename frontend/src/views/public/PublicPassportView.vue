<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { useRoute, useRouter } from 'vue-router'
import VerificationCard from '@/components/VerificationCard.vue'
import { countryName, pickText, shortHash, type Localized } from '@/features/passport/display'
import { expiryState, sha256Hex, type PublicEvidence } from '@/features/passport/evidence'
import { ApiError, publicApi, type Verification } from '@/services/api'

const props = defineProps<{ publicId: string }>()
const { t, n, locale } = useI18n()
const { fd } = useDates()
const route = useRoute()
const router = useRouter()

const requested = computed(() => (route.query.version ? Number(route.query.version) : undefined))
const passport = useQuery({
  queryKey: computed(() => ['public-passport', props.publicId, requested.value]),
  queryFn: () => publicApi.passport(props.publicId, requested.value),
  retry: (count, e) => !(e instanceof ApiError && e.problem.status === 404) && count < 2,
})
const p = computed(() => passport.data.value)
const doc = computed(() => p.value?.payload as Record<string, any> | undefined)
const notFound = computed(() => passport.error.value instanceof ApiError && passport.error.value.problem.status === 404)

// Independent check runs automatically for the version on screen
const verification = useQuery({
  queryKey: computed(() => ['verify', props.publicId, p.value?.passportVersion]),
  queryFn: () => publicApi.verify(props.publicId, p.value!.passportVersion),
  enabled: computed(() => !!p.value),
  staleTime: 0,
})

const text = (v: Localized) => pickText(v, locale.value)
const pct = (bp: number) => n(bp / 100, { maximumFractionDigits: 2 })
const attrs = computed(() => (doc.value?.product?.categoryAttributes ?? {}) as Record<string, any>)
const yesNo = (v: unknown) => (v === true ? t('common.yes') : v === false ? t('common.no') : undefined)

function showVersion(v: number): void {
  void router.replace({ query: v === p.value?.currentVersion ? {} : { version: String(v) } })
}

// Evidence: the file is not on the chain, its SHA-256 is. Anyone can hash a file locally and compare.
const evidence = computed(() => (doc.value?.complianceEvidence ?? []) as PublicEvidence[])
const fileChecks = ref<Record<string, 'match' | 'mismatch'>>({})
watch(() => p.value?.passportVersion, () => (fileChecks.value = {}))
async function checkFile(e: Event, expected: string): Promise<void> {
  const input = e.target as HTMLInputElement
  const f = input.files?.[0]
  if (!f) return
  fileChecks.value = { ...fileChecks.value, [expected]: (await sha256Hex(await f.arrayBuffer())) === expected ? 'match' : 'mismatch' }
  input.value = ''
}

// Tamper demo: edit a copy in the browser, the server re-hashes it and compares with the chain. Nothing is stored.
const tamperOpen = ref(false)
const tamperText = ref('')
const tamperResult = ref<Verification | null>(null)
const tamperError = ref<string | null>(null)
const tamperBusy = ref(false)
watch(
  () => p.value?.passportVersion,
  () => {
    tamperText.value = p.value ? JSON.stringify(p.value.payload, null, 2) : ''
    tamperResult.value = null
  },
  { immediate: true },
)
function quickEdit(): void {
  try {
    const copy = JSON.parse(tamperText.value)
    if (copy?.composition?.[0]) copy.composition[0].percentageBasisPoints = copy.composition[0].percentageBasisPoints === 10000 ? 9999 : 10000
    tamperText.value = JSON.stringify(copy, null, 2)
  } catch {
    tamperError.value = 'tamper.invalidJson'
  }
}
async function checkCopy(): Promise<void> {
  tamperError.value = null
  tamperResult.value = null
  let parsed: unknown
  try {
    parsed = JSON.parse(tamperText.value)
  } catch {
    tamperError.value = 'tamper.invalidJson'
    return
  }
  tamperBusy.value = true
  try {
    tamperResult.value = await publicApi.verifyPayload(props.publicId, p.value!.passportVersion, parsed)
  } catch (e) {
    tamperError.value = e instanceof ApiError && e.problem.status === 422 ? 'tamper.invalidJson' : 'tamper.failed'
  } finally {
    tamperBusy.value = false
  }
}
</script>

<template>
  <p v-if="passport.isPending.value" class="text-muted" role="status">{{ t('common.loading') }}</p>
  <section v-else-if="notFound" class="tp-card text-center">
    <h1 class="text-xl font-semibold text-brand-ink">{{ t('passport.notFound') }}</h1>
    <p class="mt-2 text-muted">{{ t('passport.notFoundHelp') }}</p>
    <p class="mt-2 font-mono text-sm">{{ publicId }}</p>
  </section>
  <div v-else-if="passport.isError.value" class="rounded-md bg-danger/10 p-4 text-danger" role="alert">
    {{ t('common.loadFailed') }} <button type="button" class="ml-2 underline" @click="passport.refetch()">{{ t('common.retry') }}</button>
  </div>

  <article v-else-if="p && doc" class="space-y-6">
    <header class="tp-card">
      <p class="text-sm text-muted">{{ t('passport.title') }} · <span class="font-mono">{{ p.publicId }}</span></p>
      <h1 class="mt-1 text-2xl font-semibold text-brand-ink">{{ text(doc.product.name) ?? doc.product.sku }}</h1>
      <p class="mt-1 text-muted">
        <template v-if="attrs.furnitureType">{{ t(`furniture.${attrs.furnitureType}`) }} · </template>{{ doc.manufacturer.name }}
      </p>
      <p class="mt-3 text-sm">
        {{ t('passport.versionLine', { v: p.passportVersion, total: p.currentVersion, date: fd(p.publishedAt, 'short') }) }}
        <span v-if="!p.isCurrent" class="ml-2 rounded bg-warning/10 px-2 py-0.5 text-warning">{{ t('passport.oldVersion') }}</span>
        <span v-if="p.status === 'REVOKED'" class="ml-2 rounded bg-danger/10 px-2 py-0.5 text-danger">{{ t('passport.revoked') }}</span>
      </p>
      <p v-if="text(doc.product.description)" class="mt-3">{{ text(doc.product.description) }}</p>
      <div v-if="p.status === 'REVOKED'" class="mt-4 rounded-md border border-danger/30 bg-danger/10 p-3 text-danger" role="alert" data-testid="revoked-banner">
        <p class="font-semibold">{{ t('revoke.publicTitle') }}</p>
        <p class="mt-1 text-sm">{{ t('revoke.publicBody') }}</p>
      </div>
    </header>

    <section aria-labelledby="verify-h" class="tp-card">
      <h2 id="verify-h" class="text-lg font-semibold text-brand-ink">{{ t('verify.title') }}</h2>
      <p class="mt-1 text-sm text-muted">{{ t('verify.intro') }}</p>
      <div class="mt-3">
        <p v-if="verification.isFetching.value" class="text-muted" role="status">{{ t('verify.checking') }}</p>
        <p v-else-if="verification.isError.value" class="text-danger" role="alert">{{ t('verify.failed') }}</p>
        <VerificationCard v-else-if="verification.data.value" :result="verification.data.value" />
      </div>
      <button type="button" class="tp-btn-secondary mt-3" :disabled="verification.isFetching.value" @click="verification.refetch()">
        {{ t('verify.again') }}
      </button>
      <p class="mt-3 text-xs text-muted">{{ t('verify.limits') }}</p>
    </section>

    <section aria-labelledby="origin-h" class="tp-card">
      <h2 id="origin-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.origin') }}</h2>
      <dl class="mt-3 grid gap-x-6 gap-y-2 sm:grid-cols-2">
        <div><dt class="text-sm text-muted">{{ t('fields.originCountry') }}</dt><dd>{{ countryName(doc.product.originCountry, locale) }}</dd></div>
        <div v-if="doc.product.manufacturedOn"><dt class="text-sm text-muted">{{ t('fields.manufacturedOn') }}</dt><dd>{{ fd(doc.product.manufacturedOn, 'date') }}</dd></div>
        <div><dt class="text-sm text-muted">{{ t('passport.manufacturer') }}</dt><dd>{{ doc.manufacturer.name }} ({{ countryName(doc.manufacturer.countryCode, locale) }})</dd>
          <dd class="text-xs text-muted">{{ t('passport.manufacturerDeclared') }}</dd></div>
        <div><dt class="text-sm text-muted">{{ t('passport.facility') }}</dt><dd>{{ doc.manufacturer.facility.name }}, {{ doc.manufacturer.facility.city }}, {{ countryName(doc.manufacturer.facility.countryCode, locale) }}</dd></div>
        <div v-if="doc.product.serialNumber"><dt class="text-sm text-muted">{{ t('fields.serialNumber') }}</dt><dd class="font-mono">{{ doc.product.serialNumber }}</dd></div>
        <div v-if="doc.product.batchNumber"><dt class="text-sm text-muted">{{ t('fields.batchNumber') }}</dt><dd class="font-mono">{{ doc.product.batchNumber }}</dd></div>
        <div><dt class="text-sm text-muted">SKU</dt><dd class="font-mono">{{ doc.product.sku }}</dd></div>
        <div v-if="doc.product.gtin"><dt class="text-sm text-muted">GTIN</dt><dd class="font-mono">{{ doc.product.gtin }}</dd></div>
        <div><dt class="text-sm text-muted">{{ t('products.granularity') }}</dt><dd>{{ t(`granularity.${doc.granularity}`) }}</dd></div>
      </dl>
    </section>

    <section aria-labelledby="mat-h" class="tp-card">
      <h2 id="mat-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.materials') }}</h2>
      <ul class="mt-3 space-y-3">
        <li v-for="(m, i) in doc.composition" :key="i">
          <div class="flex justify-between gap-3">
            <span>{{ m.material }}<span v-if="m.originCountry" class="text-sm text-muted"> · {{ countryName(m.originCountry, locale) }}</span></span>
            <span class="font-medium">{{ pct(m.percentageBasisPoints) }} %</span>
          </div>
          <div class="mt-1 h-2 rounded bg-surface" aria-hidden="true"><div class="h-2 rounded bg-accent" :style="{ width: `${m.percentageBasisPoints / 100}%` }" /></div>
          <p v-if="m.recycledContentBasisPoints != null" class="mt-1 text-sm text-muted">{{ t('passport.recycled', { p: pct(m.recycledContentBasisPoints) }) }}</p>
        </li>
      </ul>
    </section>

    <section aria-labelledby="details-h" class="tp-card">
      <h2 id="details-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.details') }}</h2>
      <dl class="mt-3 grid gap-x-6 gap-y-2 sm:grid-cols-2">
        <div v-if="attrs.dimensionsMm"><dt class="text-sm text-muted">{{ t('fields.dimensions') }}</dt><dd>{{ attrs.dimensionsMm.width }} × {{ attrs.dimensionsMm.depth }} × {{ attrs.dimensionsMm.height }} mm</dd></div>
        <div><dt class="text-sm text-muted">{{ t('fields.weightKg') }}</dt><dd>{{ n(doc.product.weightGrams / 1000, { maximumFractionDigits: 3 }) }}</dd></div>
        <div v-if="attrs.woodSpecies"><dt class="text-sm text-muted">{{ t('fields.woodSpecies') }}</dt><dd>{{ attrs.woodSpecies.join(', ') }}</dd></div>
        <div v-if="attrs.surfaceFinish"><dt class="text-sm text-muted">{{ t('fields.surfaceFinish') }}</dt><dd>{{ attrs.surfaceFinish }}</dd></div>
        <div v-if="yesNo(attrs.disassemblable)"><dt class="text-sm text-muted">{{ t('fields.disassemblable') }}</dt><dd>{{ yesNo(attrs.disassemblable) }}</dd></div>
        <div v-if="yesNo(attrs.assemblyRequired)"><dt class="text-sm text-muted">{{ t('fields.assemblyRequired') }}</dt><dd>{{ yesNo(attrs.assemblyRequired) }}</dd></div>
      </dl>
    </section>

    <section aria-labelledby="circ-h" class="tp-card">
      <h2 id="circ-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.circularity') }}</h2>
      <dl class="mt-3 space-y-3">
        <div><dt class="text-sm text-muted">{{ t('passport.warranty') }}</dt><dd>{{ t('passport.months', { n: doc.product.warrantyMonths }) }}</dd></div>
        <div v-if="doc.circularity.sparePartsAvailableMonths != null"><dt class="text-sm text-muted">{{ t('passport.spareParts') }}</dt><dd>{{ t('passport.months', { n: doc.circularity.sparePartsAvailableMonths }) }}</dd></div>
        <div v-if="text(doc.circularity.careInstructions)"><dt class="text-sm text-muted">{{ t('passport.care') }}</dt><dd class="whitespace-pre-line">{{ text(doc.circularity.careInstructions) }}</dd></div>
        <div><dt class="text-sm text-muted">{{ t('passport.repair') }}</dt><dd class="whitespace-pre-line">{{ text(doc.circularity.repairInstructions) }}</dd></div>
        <div><dt class="text-sm text-muted">{{ t('passport.recycling') }}</dt><dd class="whitespace-pre-line">{{ text(doc.circularity.recyclingInstructions) }}</dd></div>
      </dl>
    </section>

    <section v-if="evidence.length" aria-labelledby="evd-h" class="tp-card">
      <h2 id="evd-h" class="text-lg font-semibold text-brand-ink">{{ t('evidence.publicTitle') }}</h2>
      <p class="mt-1 text-sm text-muted">{{ t('evidence.publicIntro') }}</p>
      <ul class="mt-3 space-y-4">
        <li v-for="d in evidence" :key="d.sha256" class="rounded-md border border-brand/10 p-3">
          <div class="flex flex-wrap items-baseline justify-between gap-2">
            <p class="font-medium">{{ d.title }}</p>
            <span v-if="expiryState(d.expiryDate) === 'expired'" class="rounded bg-danger/10 px-2 py-0.5 text-sm text-danger">✕ {{ t('evidence.expired') }}</span>
            <span v-else-if="expiryState(d.expiryDate) === 'valid'" class="rounded bg-accent-strong/10 px-2 py-0.5 text-sm text-accent-strong">✓ {{ t('evidence.valid') }}</span>
          </div>
          <dl class="mt-2 grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
            <div><dt class="text-muted">{{ t('evidence.type') }}</dt><dd>{{ t(`evidence.types.${d.documentType}`) }}</dd></div>
            <div><dt class="text-muted">{{ t('evidence.issuer') }}</dt><dd>{{ d.issuer }}</dd></div>
            <div v-if="d.certificateNumber"><dt class="text-muted">{{ t('evidence.number') }}</dt><dd class="font-mono">{{ d.certificateNumber }}</dd></div>
            <div v-if="d.issueDate || d.expiryDate"><dt class="text-muted">{{ t('evidence.validity') }}</dt>
              <dd>{{ d.issueDate ? fd(d.issueDate, 'date') : '—' }} → {{ d.expiryDate ? fd(d.expiryDate, 'date') : '—' }}</dd></div>
          </dl>
          <p class="mt-2 text-xs text-warning">{{ t(`evidence.review.${d.reviewStatus}`) }}</p>
          <p class="mt-1 break-all font-mono text-xs text-muted" :title="d.sha256">SHA-256 {{ shortHash(d.sha256) }}</p>
          <div class="mt-2 flex flex-wrap items-center gap-3 text-sm">
            <a :href="publicApi.evidenceUrl(p.publicId, d.sha256)" class="tp-link px-1">{{ t('evidence.download') }}</a>
            <label class="tp-link inline-flex min-h-6 cursor-pointer items-center px-1">
              {{ t('evidence.checkFile') }}
              <input type="file" class="sr-only" @change="checkFile($event, d.sha256)" />
            </label>
            <span v-if="fileChecks[d.sha256] === 'match'" class="text-accent-strong" role="status">✓ {{ t('evidence.fileMatch') }}</span>
            <span v-else-if="fileChecks[d.sha256] === 'mismatch'" class="text-danger" role="alert">✕ {{ t('evidence.fileMismatch') }}</span>
          </div>
        </li>
      </ul>
    </section>

    <section v-if="doc.lifecycleEvents.length" aria-labelledby="life-h" class="tp-card">
      <h2 id="life-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.lifecycle') }}</h2>
      <ol class="mt-3 space-y-3 border-l-2 border-accent pl-4">
        <li v-for="e in doc.lifecycleEvents" :key="e.eventId">
          <p class="font-medium">{{ t(`events.types.${e.type}`) }} <span class="text-sm font-normal text-muted">· {{ fd(e.occurredAt, 'short') }}</span></p>
          <p v-if="text(e.description)" class="text-sm">{{ text(e.description) }}</p>
          <p class="text-xs text-muted">{{ e.actor }}</p>
        </li>
      </ol>
    </section>

    <section aria-labelledby="hist-h" class="tp-card">
      <h2 id="hist-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.history') }}</h2>
      <ul class="mt-3 divide-y divide-brand/5">
        <li v-for="v in p.versions" :key="v.passportVersion" class="flex flex-wrap items-center justify-between gap-2 py-2">
          <span>v{{ v.passportVersion }} · {{ fd(v.publishedAt, 'short') }}
            <span v-if="v.passportVersion === p.currentVersion" class="text-sm text-accent-strong"> · {{ t('passport.current') }}</span></span>
          <button v-if="v.passportVersion !== p.passportVersion" type="button" class="tp-link px-1 text-sm" @click="showVersion(v.passportVersion)">
            {{ t('passport.viewVersion', { v: v.passportVersion }) }}
          </button>
          <span v-else class="text-sm text-muted">{{ t('passport.viewing') }}</span>
        </li>
      </ul>
    </section>

    <section aria-labelledby="tamper-h" class="tp-card">
      <h2 id="tamper-h" class="text-lg font-semibold text-brand-ink">{{ t('tamper.title') }}</h2>
      <p class="mt-1 text-sm text-muted">{{ t('tamper.intro') }}</p>
      <button type="button" class="tp-btn-secondary mt-3" :aria-expanded="tamperOpen" aria-controls="tamper-box" @click="tamperOpen = !tamperOpen">
        {{ tamperOpen ? t('tamper.hide') : t('tamper.show') }}
      </button>
      <div v-show="tamperOpen" id="tamper-box" class="mt-3 space-y-3">
        <label for="tamper-json" class="tp-label">{{ t('tamper.label', { v: p.passportVersion }) }}</label>
        <textarea id="tamper-json" v-model="tamperText" class="tp-input h-64 font-mono text-xs" spellcheck="false" />
        <div class="flex flex-wrap gap-3">
          <button type="button" class="tp-btn-secondary" @click="quickEdit">{{ t('tamper.quickEdit') }}</button>
          <button type="button" class="tp-btn-primary" :disabled="tamperBusy" @click="checkCopy">{{ t('tamper.check') }}</button>
        </div>
        <p v-if="tamperError" class="text-sm text-danger" role="alert">{{ t(tamperError) }}</p>
        <VerificationCard v-if="tamperResult" :result="tamperResult" tamper />
        <p class="text-xs text-muted">{{ t('tamper.note') }}</p>
      </div>
    </section>

    <section aria-labelledby="qr-h" class="tp-card text-center">
      <h2 id="qr-h" class="text-lg font-semibold text-brand-ink">{{ t('passport.qr') }}</h2>
      <img :src="publicApi.qrUrl(p.publicId, 'svg')" :alt="t('publish.qrAlt', { id: p.publicId })" class="mx-auto mt-3 h-44 w-44" />
      <p class="mt-1 text-sm text-muted">{{ t('passport.qrHelp') }}</p>
      <div class="mt-2 flex justify-center gap-4 text-sm">
        <a :href="publicApi.qrUrl(p.publicId, 'png')" :download="`${p.publicId}.png`" class="tp-link px-1">PNG</a>
        <a :href="publicApi.qrUrl(p.publicId, 'svg')" :download="`${p.publicId}.svg`" class="tp-link px-1">SVG</a>
      </div>
    </section>
  </article>
</template>
