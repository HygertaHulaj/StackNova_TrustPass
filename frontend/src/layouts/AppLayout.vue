<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import { Activity, BadgeCheck, Building2, FileBadge, LayoutDashboard, LogOut, Menu, Package, QrCode, X } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'
import { useAuthStore } from '@/stores/auth'

const { t } = useI18n()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const queryClient = useQueryClient()
const navItems = computed(() => [
  { to: '/app/dashboard', label: 'nav.dashboard', icon: LayoutDashboard },
  { to: '/app/products', label: 'nav.products', icon: Package },
  { to: '/app/passports', label: 'nav.passports', icon: BadgeCheck },
  { to: '/app/certificates', label: 'nav.certificates', icon: FileBadge },
  { to: '/app/qr-codes', label: 'nav.qrCodes', icon: QrCode },
  ...(auth.membership?.role === 'OWNER' ? [{ to: '/app/activity', label: 'nav.activity', icon: Activity }] : []),
  { to: '/app/organization', label: 'nav.organization', icon: Building2 },
])
const initials = computed(() =>
  (auth.me?.fullName ?? '?').split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase(),
)

// Phones: the menu is a drawer; it closes on navigation and with Escape
const menuOpen = ref(false)
// While closed on a phone the drawer is off-screen: make it inert so keyboard focus cannot land in it
const mq = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(max-width: 767px)') : null
const isPhone = ref(mq?.matches ?? false)
mq?.addEventListener?.('change', (e) => (isPhone.value = e.matches))
watch(() => route.fullPath, () => (menuOpen.value = false))
function onKey(e: KeyboardEvent): void {
  if (e.key === 'Escape') menuOpen.value = false
}

async function signOut(): Promise<void> {
  await queryClient.cancelQueries()
  queryClient.clear() // never show one user's cached data to the next
  await auth.logout().catch(() => undefined)
  await router.replace({ name: 'login' })
}
</script>

<template>
  <div class="min-h-screen md:flex" @keydown="onKey">
    <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:m-2 focus:rounded focus:bg-white focus:p-2">{{ t('nav.skipToContent') }}</a>

    <!-- Phone top bar -->
    <div class="sticky top-0 z-30 flex items-center justify-between bg-brand-ink px-4 py-3 text-white md:hidden">
      <span class="text-lg font-semibold">{{ t('app.name') }}</span>
      <button type="button" class="inline-flex h-10 w-10 items-center justify-center rounded-md hover:bg-white/10"
        :aria-expanded="menuOpen" aria-controls="app-nav" :aria-label="t(menuOpen ? 'nav.closeMenu' : 'nav.openMenu')" @click="menuOpen = !menuOpen">
        <X v-if="menuOpen" class="h-6 w-6" aria-hidden="true" />
        <Menu v-else class="h-6 w-6" aria-hidden="true" />
      </button>
    </div>
    <div v-if="menuOpen" class="fixed inset-0 z-30 bg-black/40 md:hidden" aria-hidden="true" @click="menuOpen = false" />

    <nav id="app-nav" :aria-label="t('app.name')"
      class="fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-brand-ink text-white transition-transform md:sticky md:top-0 md:h-screen md:w-60 md:translate-x-0"
      :class="menuOpen ? 'translate-x-0' : '-translate-x-full'" :inert="isPhone && !menuOpen">
      <div class="flex items-center gap-2 px-5 py-5">
        <span class="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-brand-ink" aria-hidden="true"><BadgeCheck class="h-5 w-5" /></span>
        <span class="text-lg font-semibold">{{ t('app.name') }}</span>
      </div>
      <ul class="flex-1 space-y-1 overflow-y-auto px-3">
        <li v-for="item in navItems" :key="item.to">
          <RouterLink :to="item.to" class="flex items-center gap-3 rounded-md px-3 py-2.5 text-white/85 hover:bg-white/10 hover:text-white"
            active-class="!bg-white/15 !text-white font-medium">
            <component :is="item.icon" class="h-5 w-5 shrink-0" aria-hidden="true" />{{ t(item.label) }}
          </RouterLink>
        </li>
      </ul>
      <div v-if="auth.me" class="border-t border-white/10 p-4 md:hidden">
        <p class="text-sm font-medium">{{ auth.me.fullName }}</p>
        <p class="text-xs text-white/70">{{ auth.membership?.organizationName }}</p>
      </div>
    </nav>

    <div class="min-w-0 flex-1">
      <header class="flex flex-wrap items-center justify-end gap-3 border-b border-brand/10 bg-white px-4 py-3 md:px-8">
        <div v-if="auth.me" class="mr-auto hidden items-center gap-3 md:flex">
          <span class="inline-flex h-9 w-9 items-center justify-center rounded-full bg-brand/10 text-sm font-semibold text-brand" aria-hidden="true">{{ initials }}</span>
          <div class="text-sm leading-tight">
            <p class="font-medium text-brand-ink">{{ auth.me.fullName }} <span class="font-normal text-muted">· {{ t(`roles.${auth.membership?.role}`) }}</span></p>
            <p class="text-muted">{{ auth.membership?.organizationName }}</p>
          </div>
        </div>
        <LanguageSwitcher />
        <button type="button" class="tp-btn-secondary" @click="signOut"><LogOut class="h-4 w-4" aria-hidden="true" />{{ t('nav.logout') }}</button>
      </header>
      <main id="main" class="mx-auto max-w-7xl p-4 md:p-8"><RouterView /></main>
    </div>
  </div>
</template>
