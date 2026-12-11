<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDates } from '@/features/dates'
import { countryName } from '@/features/passport/display'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t, locale } = useI18n()
const { fd } = useDates()
const auth = useAuthStore()
const org = useQuery({ queryKey: computed(() => ['organization', auth.organizationId]), queryFn: api.organization })
</script>

<template>
  <section>
    <h1 class="text-2xl font-semibold text-brand-ink">{{ t('nav.organization') }}</h1>
    <p v-if="org.isPending.value" class="mt-6 text-muted" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="org.isError.value" class="mt-6 text-danger" role="alert">{{ t('common.loadFailed') }}</p>
    <template v-else-if="org.data.value">
      <div class="tp-card mt-6">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <h2 class="text-xl font-semibold text-brand-ink">{{ org.data.value.name }}</h2>
          <span class="rounded px-2 py-0.5 text-sm" :class="org.data.value.verificationStatus === 'VERIFIED' ? 'bg-accent-strong/10 text-accent-strong' : 'bg-warning/10 text-warning'">
            {{ t(`organization.verification.${org.data.value.verificationStatus}`) }}
          </span>
        </div>
        <dl class="mt-4 grid gap-x-6 gap-y-3 sm:grid-cols-2">
          <div><dt class="text-sm text-muted">{{ t('organization.identifier') }}</dt><dd class="font-mono">{{ org.data.value.publicIdentifier }}</dd></div>
          <div><dt class="text-sm text-muted">{{ t('organization.type') }}</dt><dd>{{ t(`organization.types.${org.data.value.organizationType}`) }}</dd></div>
          <div><dt class="text-sm text-muted">{{ t('organization.country') }}</dt><dd>{{ countryName(org.data.value.countryCode, locale) }}</dd></div>
          <div><dt class="text-sm text-muted">{{ t('organization.registration') }}</dt><dd>{{ org.data.value.registrationNumber ?? '—' }}</dd></div>
          <div><dt class="text-sm text-muted">{{ t('organization.website') }}</dt>
            <dd><a v-if="org.data.value.website" :href="org.data.value.website" target="_blank" rel="noopener" class="tp-link">{{ org.data.value.website }}</a><span v-else>—</span></dd></div>
          <div><dt class="text-sm text-muted">{{ t('organization.contact') }}</dt><dd>{{ org.data.value.contactEmail ?? '—' }}</dd></div>
          <div><dt class="text-sm text-muted">{{ t('organization.since') }}</dt><dd>{{ fd(org.data.value.createdAt, 'date') }}</dd></div>
        </dl>
        <p class="mt-4 text-xs text-muted">{{ t('organization.verificationNote') }}</p>
      </div>
      <div class="tp-card mt-6 overflow-x-auto p-0 md:p-0" tabindex="0" role="region" :aria-label="t('organization.members')">
        <h2 class="px-4 pt-4 text-lg font-semibold text-brand-ink md:px-6">{{ t('organization.members') }}</h2>
        <table class="mt-2 w-full text-left text-sm">
          <thead class="border-b border-brand/10 text-muted">
            <tr>
              <th scope="col" class="px-4 py-3 font-medium md:px-6">{{ t('organization.name') }}</th>
              <th scope="col" class="px-4 py-3 font-medium">Email</th>
              <th scope="col" class="px-4 py-3 font-medium">{{ t('organization.role') }}</th>
              <th scope="col" class="px-4 py-3 font-medium">{{ t('organization.joined') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in org.data.value.members" :key="m.email" class="border-b border-brand/5 last:border-0">
              <td class="px-4 py-3 md:px-6">{{ m.fullName }}<span v-if="m.status !== 'ACTIVE'" class="ml-2 text-xs text-muted">({{ m.status }})</span></td>
              <td class="px-4 py-3">{{ m.email }}</td>
              <td class="px-4 py-3">{{ t(`roles.${m.role}`) }}<span class="block text-xs text-muted">{{ t(`organization.roleHelp.${m.role}`) }}</span></td>
              <td class="px-4 py-3">{{ fd(m.joinedAt, 'date') }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>
</template>
