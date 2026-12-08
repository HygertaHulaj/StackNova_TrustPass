<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import NotBuilt from '@/components/NotBuilt.vue'

defineProps<{ publicId: string }>()
const { t } = useI18n()
</script>

<template>
  <NotBuilt :title="t('passport.title')" task="T-B03" />
  <p class="mt-2 text-sm text-muted">{{ t('passport.id') }}: <code>{{ publicId }}</code></p>
</template>
