<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { SUPPORTED_LOCALES, setLocale, type Locale } from '@/i18n'

const { t, locale } = useI18n()
</script>

<template>
  <div role="group" :aria-label="t('language.label')" class="inline-flex rounded-md border border-brand/20 bg-white p-0.5 text-sm">
    <button
      v-for="code in SUPPORTED_LOCALES"
      :key="code"
      type="button"
      :lang="code"
      :aria-pressed="locale === code"
      class="rounded px-2.5 py-1 font-medium transition-colors"
      :class="locale === code ? 'bg-brand text-white' : 'text-brand-ink hover:bg-surface'"
      @click="setLocale(code as Locale)"
    >
      {{ t(`language.${code}`) }}
    </button>
  </div>
</template>
