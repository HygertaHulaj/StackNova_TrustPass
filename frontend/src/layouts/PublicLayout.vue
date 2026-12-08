<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'

const { t } = useI18n()
</script>

<template>
  <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-white focus:p-2">
    {{ t('nav.skipToContent') }}
  </a>
  <header class="border-b border-brand/10 bg-white">
    <div class="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3">
      <RouterLink to="/" class="text-lg font-semibold text-brand">{{ t('app.name') }}</RouterLink>
      <div class="flex items-center gap-3">
        <LanguageSwitcher />
        <RouterLink to="/login" class="inline-flex min-h-8 items-center px-1 text-sm font-medium text-accent-strong underline-offset-4 hover:underline">
          {{ t('nav.login') }}
        </RouterLink>
      </div>
    </div>
  </header>
  <main id="main" class="mx-auto max-w-5xl px-4 py-8">
    <RouterView />
  </main>
</template>
