import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, ApiError, setOrganization, type Me } from '@/services/api'

const WRITE_ROLES = ['OWNER', 'EDITOR', 'PUBLISHER']
const PUBLISH_ROLES = ['OWNER', 'PUBLISHER']

/** UX state only: the backend re-checks the session and role on every request (ADR-007). */
export const useAuthStore = defineStore('auth', () => {
  const me = ref<Me | null>(null)
  const loaded = ref(false)
  const organizationId = ref<string | null>(null)

  const membership = computed(
    () => me.value?.memberships.find((m) => m.organizationId === organizationId.value) ?? me.value?.memberships[0] ?? null,
  )
  const canWrite = computed(() => !!membership.value && WRITE_ROLES.includes(membership.value.role))
  const canPublish = computed(() => !!membership.value && PUBLISH_ROLES.includes(membership.value.role))

  function apply(next: Me | null): void {
    me.value = next
    loaded.value = true
    const first = next?.memberships[0]?.organizationId ?? null
    const keep = next?.memberships.some((m) => m.organizationId === organizationId.value)
    organizationId.value = keep ? organizationId.value : first
    // Header only needed when the user has several organisations
    setOrganization(next && next.memberships.length > 1 ? organizationId.value : null)
  }

  async function fetchMe(): Promise<void> {
    try {
      apply(await api.me())
    } catch (e) {
      if (e instanceof ApiError && e.problem.status === 401) apply(null)
      else throw e
    }
  }

  async function login(email: string, password: string): Promise<void> {
    apply(await api.login(email, password))
  }

  async function logout(): Promise<void> {
    try {
      await api.logout()
    } finally {
      apply(null)
    }
  }

  function sessionExpired(): void {
    apply(null)
  }

  return { me, loaded, organizationId, membership, canWrite, canPublish, fetchMe, login, logout, sessionExpired }
})
