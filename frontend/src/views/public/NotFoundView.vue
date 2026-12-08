<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<template>
  <h1 class="text-2xl font-semibold">{{ t('notFound.title') }}</h1>
  <RouterLink to="/" class="mt-4 inline-block text-accent-strong underline">{{ t('notFound.back') }}</RouterLink>
</template>
