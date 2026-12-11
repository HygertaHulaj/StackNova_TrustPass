<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { BadgeCheck, Ban, FileClock, FilePlus2, Package, ShieldCheck } from 'lucide-vue-next'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { api, ApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, te, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const org = computed(() => auth.organizationId)
// Every number comes from the backend; nothing is estimated in the browser.
const summary = useQuery({ queryKey: computed(() => ['dashboard', org.value]), queryFn: api.dashboard })
const passports = useQuery({ queryKey: computed(() => ['passports', org.value, '']), queryFn: () => api.passports() })
const evidence = useQuery({ queryKey: computed(() => ['evidence-overview', org.value]), queryFn: api.evidenceOverview })
const activity = useQuery({
  queryKey: computed(() => ['audit', org.value, 'dashboard']),
  queryFn: () => api.auditLog(1, 6),
  retry: (n, e) => !(e instanceof ApiError && e.problem.status === 403) && n < 2,
})

const SOON_MS = 60 * 24 * 3600 * 1000
const cards = computed(() => {
  const s = summary.data.value
  const p = passports.data.value
  if (!s || !p) return []
  const active = p.filter((x) => x.status === 'ACTIVE').length
  const revoked = p.length - active
  const activeProducts = s.totalProducts - s.archivedProducts
  const now = Date.now()
  const expiring = (evidence.data.value ?? []).filter(
    (e) => e.expiryDate && new Date(e.expiryDate).getTime() - now < SOON_MS,
  ).length
  return [
    { key: 'products', value: activeProducts, icon: Package, tone: 'text-brand' },
    { key: 'active', value: active, icon: BadgeCheck, tone: 'text-accent-strong' },
    { key: 'unpublished', value: Math.max(0, activeProducts - p.length), icon: FileClock, tone: 'text-warning' },
    { key: 'revoked', value: revoked, icon: Ban, tone: 'text-danger' },
    { key: 'expiring', value: expiring, icon: ShieldCheck, tone: expiring ? 'text-warning' : 'text-brand' },
  ]
})
const recent = computed(() =>
  [...(passports.data.value ?? [])].sort((a, b) => b.lastPublishedAt.localeCompare(a.lastPublishedAt)).slice(0, 5),
)
const name = (n: Record<string, string>, sku: string) => n[locale.value] ?? n.en ?? n.sq ?? sku
const actionLabel = (a: string) => {
  const key = `activity.actions.${a.replace(/\./g, '_')}`
  return te(key) ? t(key) : a
}
const loading = computed(() => summary.isPending.value || passports.isPending.value)
const failed = computed(() => summary.isError.value || passports.isError.value)
</script>

<template>
  <section>
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.dashboard') }}</h1>
        <p class="mt-1 text-muted">{{ t('dashboard.welcome', { name: auth.me?.fullName ?? '' }) }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink :to="{ name: 'passports' }" class="tp-btn-secondary">{{ t('dashboard.viewPassports') }}</RouterLink>
        <RouterLink v-if="auth.canWrite" :to="{ name: 'product-new' }" class="tp-btn-primary">
          <FilePlus2 class="h-4 w-4" aria-hidden="true" />{{ t('products.new') }}
        </RouterLink>
      </div>
    </div>

    <p v-if="loading" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <div v-else-if="failed" class="mt-6 rounded-md bg-danger/10 p-4 text-danger" role="alert">
      {{ t('common.loadFailed') }}
      <button type="button" class="ml-2 underline" @click="summary.refetch(); passports.refetch()">{{ t('common.retry') }}</button>
    </div>
    <template v-else>
      <dl class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div v-for="c in cards" :key="c.key" class="tp-card flex items-start gap-3" :data-testid="`stat-${c.key}`">
          <component :is="c.icon" class="mt-0.5 h-6 w-6 shrink-0" :class="c.tone" aria-hidden="true" />
          <div>
            <dt class="text-sm text-muted">{{ t(`dashboard.stats.${c.key}`) }}</dt>
            <dd class="mt-1 text-3xl font-semibold text-brand-ink">{{ c.value }}</dd>
          </div>
        </div>
      </dl>

      <p v-if="summary.data.value?.totalProducts === 0" class="tp-card mt-6 text-muted">{{ t('dashboard.empty') }}</p>

      <div class="mt-6 grid gap-6 lg:grid-cols-2">
        <section class="tp-card" aria-labelledby="recent-passports">
          <div class="flex items-center justify-between gap-2">
            <h2 id="recent-passports" class="text-lg font-semibold text-brand-ink">{{ t('dashboard.recentPassports') }}</h2>
            <RouterLink :to="{ name: 'passports' }" class="tp-link text-sm">{{ t('dashboard.all') }}</RouterLink>
          </div>
          <p v-if="!recent.length" class="mt-3 text-sm text-muted">{{ t('passports.empty') }}</p>
          <ul v-else class="mt-3 divide-y divide-brand/5">
            <li v-for="p in recent" :key="p.publicId" class="flex flex-wrap items-center justify-between gap-2 py-3">
              <div class="min-w-0">
                <RouterLink :to="{ name: 'product-edit', params: { id: p.productId }, query: { step: '4' } }" class="tp-link">
                  {{ name(p.productName, p.sku) }}
                </RouterLink>
                <span class="block font-mono text-xs text-muted">{{ p.publicId }} · v{{ p.currentVersion }} · {{ fd(p.lastPublishedAt, 'short') }}</span>
              </div>
              <div class="flex items-center gap-3">
                <span class="rounded px-2 py-0.5 text-sm" :class="p.status === 'REVOKED' ? 'bg-danger/10 text-danger' : 'bg-accent-strong/10 text-accent-strong'">
                  {{ p.status === 'REVOKED' ? '✕' : '✓' }} {{ t(`passports.${p.status}`) }}
                </span>
                <a :href="`/p/${p.publicId}`" target="_blank" rel="noopener" class="tp-link text-sm">{{ t('passports.open') }} ↗</a>
              </div>
            </li>
          </ul>
        </section>

        <section class="tp-card" aria-labelledby="recent-activity">
          <div class="flex items-center justify-between gap-2">
            <h2 id="recent-activity" class="text-lg font-semibold text-brand-ink">{{ t('dashboard.recentActivity') }}</h2>
            <RouterLink v-if="activity.data.value" :to="{ name: 'activity' }" class="tp-link text-sm">{{ t('dashboard.all') }}</RouterLink>
          </div>
          <p v-if="activity.isError.value" class="mt-3 text-sm text-muted">{{ t('activity.ownersOnly') }}</p>
          <p v-else-if="activity.isPending.value" class="mt-3 text-sm text-muted">{{ t('common.loading') }}</p>
          <p v-else-if="!activity.data.value?.items.length" class="mt-3 text-sm text-muted">{{ t('activity.empty') }}</p>
          <ol v-else class="mt-3 space-y-3 border-l-2 border-accent/40 pl-4">
            <li v-for="e in activity.data.value.items" :key="e.id" class="text-sm">
              <span class="font-medium text-brand-ink">{{ actionLabel(e.action) }}</span>
              <span class="block text-xs text-muted">
                <time :datetime="e.createdAt">{{ fd(e.createdAt, 'short') }}</time> · {{ e.actorName ?? t('activity.system') }}
              </span>
            </li>
          </ol>
        </section>
      </div>
    </template>
  </section>
</template>
