<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { safeRedirect } from '@/router'
import { ApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const email = ref('')
const password = ref('')
const pending = ref(false)
const errorKey = ref<string | null>(null)
const expired = computed(() => route.query.expired === '1' && !errorKey.value)

async function submit(): Promise<void> {
  errorKey.value = null
  pending.value = true
  try {
    await auth.login(email.value, password.value)
    password.value = ''
    await router.replace(safeRedirect(route.query.redirect))
  } catch (e) {
    const code = e instanceof ApiError ? e.problem.code : undefined
    errorKey.value =
      code === 'invalid_credentials' ? 'login.invalid' : code === 'login_throttled' ? 'login.throttled' : 'login.unavailable'
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <section class="mx-auto max-w-md">
    <h1 class="text-2xl font-semibold text-brand-ink">{{ t('login.title') }}</h1>
    <p class="mt-2 text-muted">{{ t('login.intro') }}</p>
    <form class="tp-card mt-6 space-y-4" novalidate @submit.prevent="submit">
      <p v-if="expired" class="rounded-md bg-warning/10 p-3 text-sm text-warning" role="status">{{ t('login.expired') }}</p>
      <p v-if="errorKey" class="rounded-md bg-danger/10 p-3 text-sm text-danger" role="alert">{{ t(errorKey) }}</p>
      <div>
        <label for="email" class="tp-label">{{ t('login.email') }}</label>
        <input id="email" v-model="email" class="tp-input" type="email" autocomplete="username" required />
      </div>
      <div>
        <label for="password" class="tp-label">{{ t('login.password') }}</label>
        <input id="password" v-model="password" class="tp-input" type="password" autocomplete="current-password" required />
      </div>
      <button type="submit" class="tp-btn-primary w-full" :disabled="pending || !email || !password">
        {{ pending ? t('login.signingIn') : t('nav.login') }}
      </button>
    </form>
  </section>
</template>
