<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'

const { t } = useI18n()
</script>

<template>
  <div class="flex min-h-screen flex-col md:flex-row">
    <nav class="bg-brand-ink text-white md:w-60" :aria-label="t('app.name')">
      <div class="px-4 py-4 text-lg font-semibold">{{ t('app.name') }}</div>
      <ul class="flex gap-1 px-2 pb-3 md:flex-col">
        <li><RouterLink to="/app/dashboard" class="block rounded px-3 py-2 hover:bg-white/10" active-class="bg-white/15">{{ t('nav.dashboard') }}</RouterLink></li>
        <li><RouterLink to="/app/products" class="block rounded px-3 py-2 hover:bg-white/10" active-class="bg-white/15">{{ t('nav.products') }}</RouterLink></li>
      </ul>
    </nav>
    <div class="flex-1">
      <header class="flex justify-end border-b border-brand/10 bg-white px-4 py-3"><LanguageSwitcher /></header>
      <main id="main" class="p-4 md:p-8"><RouterView /></main>
    </div>
  </div>
</template>
