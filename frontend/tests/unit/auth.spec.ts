import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { router, safeRedirect } from '@/router'
import { useAuthStore } from '@/stores/auth'

const me = {
  id: 'u1', email: 'owner@demo-furniture.example', fullName: 'Demo Owner',
  memberships: [{ organizationId: 'o1', organizationName: 'Demo', organizationIdentifier: 'ORG-DEMO-01', role: 'VIEWER' }],
}
const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => vi.unstubAllGlobals())

describe('auth', () => {
  it('only accepts in-app redirect targets', () => {
    expect(safeRedirect('/app/products')).toBe('/app/products')
    for (const bad of ['https://evil.example', '//evil.example', '/login', undefined, ['/app']]) {
      expect(safeRedirect(bad)).toBe('/app/dashboard')
    }
  })

  it('sends unauthenticated visitors to login with a return path', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(401, { type: 'about:blank', title: 'x', status: 401 })))
    await router.push('/app/products')
    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.redirect).toBe('/app/products')
  })

  it('lets a signed-in user through and derives write permission from the role', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(200, me)))
    await router.push('/app/dashboard')
    expect(router.currentRoute.value.name).toBe('dashboard')
    const auth = useAuthStore()
    expect(auth.membership?.organizationIdentifier).toBe('ORG-DEMO-01')
    expect(auth.canWrite).toBe(false) // VIEWER
  })
})
