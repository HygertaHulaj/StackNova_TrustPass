<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import HashCompare from '@/components/HashCompare.vue'
import { useDates } from '@/features/dates'
import { shortHash, VERIFY_TONE } from '@/features/passport/display'
import type { Verification } from '@/services/api'

defineProps<{ result: Verification; tamper?: boolean }>()
const { t } = useI18n()
const { fd } = useDates()
const tones = {
  ok: 'border-accent-strong/40 bg-accent-strong/10 text-accent-strong',
  bad: 'border-danger/40 bg-danger/10 text-danger',
  warn: 'border-warning/40 bg-warning/10 text-warning',
}
</script>

<template>
  <div class="rounded-md border p-4" :class="tones[VERIFY_TONE[result.status] ?? 'bad']" role="status" aria-live="polite" data-testid="verify-result">
    <p class="text-xl font-semibold">
      {{ VERIFY_TONE[result.status] === 'ok' ? '✓' : VERIFY_TONE[result.status] === 'warn' ? '!' : '✕' }}
      {{ t(`verify.status.${result.status}`) }}
    </p>
    <p class="mt-1 text-sm text-ink">{{ t(`verify.explain.${result.status}${tamper ? 'Tamper' : ''}`, { v: result.passportVersion }) }}</p>
    <p v-if="result.changedFields?.length" class="mt-2 text-sm text-ink">
      {{ t('verify.changed') }} <code class="break-all">{{ result.changedFields?.join(', ') }}</code>
    </p>
    <HashCompare v-if="result.calculatedChecksum && result.blockchainChecksum" class="mt-3" :calculated="result.calculatedChecksum" :onchain="result.blockchainChecksum" />
    <details class="mt-3 text-sm text-ink">
      <summary class="flex min-h-8 cursor-pointer items-center font-medium">{{ t('verify.details') }}</summary>
      <dl class="mt-2 grid gap-x-4 gap-y-1 sm:grid-cols-[auto_1fr]">
        <template v-if="!result.blockchainChecksum">
          <dt class="text-muted">{{ t('verify.calculated') }}</dt>
          <dd class="break-all font-mono text-xs" :title="result.calculatedChecksum">{{ result.calculatedChecksum }}</dd>
        </template>
        <dt class="text-muted">{{ t('verify.method') }}</dt>
        <dd>{{ result.hashAlgorithm }} · {{ result.canonicalization }}</dd>
        <dt class="text-muted">TAR ID</dt>
        <dd class="break-all font-mono text-xs">{{ result.tarId }}</dd>
        <dt class="text-muted">{{ t('verify.chain') }}</dt>
        <dd>{{ result.chainId ?? '—' }}<span v-if="result.chainId === 31337"> ({{ t('verify.localChain') }})</span></dd>
        <dt class="text-muted">{{ t('verify.contract') }}</dt>
        <dd class="break-all font-mono text-xs">{{ result.contractAddress ?? '—' }}</dd>
        <dt class="text-muted">{{ t('verify.index') }}</dt>
        <dd>{{ result.onchainIndex }} · {{ t('verify.registryVersion') }} {{ result.registryVersion }}</dd>
        <template v-if="!tamper">
          <dt class="text-muted">{{ t('verify.registryCopy') }}</dt>
          <dd>{{ t(`verify.copy.${result.registryCopy}`) }}</dd>
        </template>
        <dt class="text-muted">{{ t('verify.checkedAt') }}</dt>
        <dd>{{ fd(result.checkedAt, 'short') }}</dd>
        <template v-if="result.errorCode">
          <dt class="text-muted">{{ t('verify.errorCode') }}</dt>
          <dd class="font-mono text-xs">{{ result.errorCode }}</dd>
        </template>
      </dl>
      <p class="mt-2 text-xs text-muted">{{ shortHash(result.calculatedChecksum) }} = SHA-256(JCS({{ t('verify.document') }}))</p>
    </details>
  </div>
</template>
