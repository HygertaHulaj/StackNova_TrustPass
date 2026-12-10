<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'
import { useAuthStore } from '@/stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const queryClient = useQueryClient()
const navItems = computed(() => [
  { to: '/app/dashboard', label: 'nav.dashboard' },
  { to: '/app/products', label: 'nav.products' },
  { to: '/app/passports', label: 'nav.passports' },
  { to: '/app/certificates', label: 'nav.certificates' },
  { to: '/app/qr-codes', label: 'nav.qrCodes' },
  ...(auth.membership?.role === 'OWNER' ? [{ to: '/app/activity', label: 'nav.activity' }] : []),
  { to: '/app/organization', label: 'nav.organization' },
])

async function signOut(): Promise<void> {
  await queryClient.cancelQueries()
  queryClient.clear() // never show one user's cached data to the next
  await auth.logout().catch(() => undefined)
  await router.replace({ name: 'login' })
}
</script>

<template>
  <div class="flex min-h-screen flex-col md:flex-row">
    <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:m-2 focus:rounded focus:bg-white focus:p-2">{{ t('nav.skipToContent') }}</a>
    <nav class="bg-brand-ink text-white md:w-60" :aria-label="t('app.name')">
      <div class="px-4 py-4 text-lg font-semibold">{{ t('app.name') }}</div>
      <ul class="flex gap-1 overflow-x-auto px-2 pb-3 md:flex-col md:overflow-visible">
        <li v-for="item in navItems" :key="item.to">
          <RouterLink :to="item.to" class="block whitespace-nowrap rounded px-3 py-2 hover:bg-white/10" active-class="bg-white/15">{{ t(item.label) }}</RouterLink>
        </li>
      </ul>
    </nav>
    <div class="min-w-0 flex-1">
      <header class="flex flex-wrap items-center justify-end gap-3 border-b border-brand/10 bg-white px-4 py-3">
        <div v-if="auth.me" class="mr-auto text-sm">
          <span class="font-medium text-brand-ink">{{ auth.membership?.organizationName }}</span>
          <span class="text-muted"> · {{ auth.me.fullName }} · {{ t(`roles.${auth.membership?.role}`) }}</span>
        </div>
        <LanguageSwitcher />
        <button type="button" class="tp-btn-secondary" @click="signOut">{{ t('nav.logout') }}</button>
      </header>
      <main id="main" class="p-4 md:p-8"><RouterView /></main>
    </div>
  </div>
</template>
