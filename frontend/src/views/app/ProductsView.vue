<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import NotBuilt from '@/components/NotBuilt.vue'

const { t } = useI18n()
</script>

<template><NotBuilt :title="t('nav.products')" task="T-B02" /></template>
