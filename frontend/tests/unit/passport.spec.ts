import { flushPromises, mount } from '@vue/test-utils'
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import PublishPanel from '@/components/PublishPanel.vue'
import VerificationCard from '@/components/VerificationCard.vue'
import { countryName, pickText, shortHash } from '@/features/passport/display'
import { i18n } from '@/i18n'
import type { Verification } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import PublicPassportView from '@/views/public/PublicPassportView.vue'

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })

const verification: Verification = {
  status: 'VERIFIED', publicId: 'TP-7Q2M9X4K1D', passportVersion: 1, tarId: 'urn:tar:eip155.31337:0xabc',
  chainId: 31337, contractAddress: '0xabc', onchainIndex: 0, registryVersion: 1, calculatedChecksum: 'a'.repeat(64),
  blockchainChecksum: 'a'.repeat(64), registryCopy: 'MATCH', hashAlgorithm: 'SHA-256', canonicalization: 'RFC8785-JCS',
  checkedAt: '2026-12-08T12:00:00Z', errorCode: null, changedFields: [],
}
const payload = {
  schemaVersion: '1.0.0', type: 'DigitalProductPassport', passportId: 'TP-7Q2M9X4K1D', passportVersion: 1,
  publicationId: 'x', publishedAt: '2026-12-08T12:00:00Z', granularity: 'ITEM', status: 'ACTIVE',
  product: { sku: 'CH-1', category: 'furniture', name: { en: 'Oak chair', sq: 'Karrige lisi' }, originCountry: 'XK',
    weightGrams: 6500, warrantyMonths: 24, serialNumber: 'S-1', categoryAttributes: { furnitureType: 'CHAIR' } },
  manufacturer: { identifier: 'ORG', name: 'Demo Workshop', countryCode: 'XK', facility: { name: 'Hall', city: 'Peja', countryCode: 'XK' } },
  composition: [{ material: 'Oak', percentageBasisPoints: 10000 }],
  circularity: { repairInstructions: { en: 'Tighten screws' }, recyclingInstructions: { en: 'Separate metal' } },
  complianceEvidence: [], lifecycleEvents: [],
}
const passport = {
  publicId: 'TP-7Q2M9X4K1D', status: 'ACTIVE', currentVersion: 1, passportVersion: 1, isCurrent: true,
  publishedAt: '2026-12-08T12:00:00Z', payload, versions: [{ passportVersion: 1, publishedAt: '2026-12-08T12:00:00Z', checksum: 'a'.repeat(64) }],
  anchor: { tarId: 'urn:tar:eip155.31337:0xabc', chainId: 31337, contractAddress: '0xabc', registryVersion: 1, onchainIndex: 0, checksum: 'a'.repeat(64) },
}

function plugins() {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/p/:publicId', component: { template: '<div/>' } }] })
  return { router, plugins: [i18n, router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] as never[] }
}

beforeEach(() => {
  setActivePinia(createPinia())
  i18n.global.locale.value = 'en'
})
afterEach(() => vi.unstubAllGlobals())

describe('passport display helpers', () => {
  it('picks the reader language with fallback and names Kosovo', () => {
    expect(pickText({ en: 'Chair', sq: 'Karrige' }, 'sq')).toBe('Karrige')
    expect(pickText({ en: 'Chair' }, 'sq')).toBe('Chair')
    expect(countryName('XK', 'sq')).toBe('Kosova')
    expect(countryName('XK', 'en')).toBe('Kosovo')
    expect(shortHash('0123456789abcdef0123456789')).toBe('0123456789…456789')
  })
})

describe('VerificationCard', () => {
  it('shows a plain-language verified result', () => {
    const w = mount(VerificationCard, { props: { result: verification }, global: { plugins: [i18n] } })
    expect(w.text()).toContain('Verified')
    expect(w.text()).toContain('matches the fingerprint on the blockchain')
  })

  it('lists changed fields for a tampered copy', () => {
    const w = mount(VerificationCard, {
      props: { result: { ...verification, status: 'MISMATCH', blockchainChecksum: 'b'.repeat(64), changedFields: ['product.originCountry'] }, tamper: true },
      global: { plugins: [i18n] },
    })
    expect(w.text()).toContain('Does not match')
    expect(w.text()).toContain('product.originCountry')
  })
})

describe('PublicPassportView', () => {
  it('renders the anchored document and verifies it automatically', async () => {
    const fetchMock = vi.fn(async (url: string) => (url.includes('/verify') ? json(200, verification) : json(200, passport)))
    vi.stubGlobal('fetch', fetchMock)
    const { router, plugins: p } = plugins()
    await router.push('/p/TP-7Q2M9X4K1D')
    const w = mount(PublicPassportView, { props: { publicId: 'TP-7Q2M9X4K1D' }, global: { plugins: p } })
    await flushPromises()
    await flushPromises()
    expect(w.text()).toContain('Oak chair')
    expect(w.text()).toContain('Kosovo')
    expect(w.get('[data-testid=verify-result]').text()).toContain('Verified')
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/public/passports/TP-7Q2M9X4K1D/verify?version=1', expect.anything())
  })

  it('shows a not-found page for unpublished passports', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(404, { type: 'about:blank', title: 'Passport not found', status: 404, code: 'passport_not_found' })))
    const { router, plugins: p } = plugins()
    await router.push('/p/TP-0000000000')
    const w = mount(PublicPassportView, { props: { publicId: 'TP-0000000000' }, global: { plugins: p } })
    await flushPromises()
    expect(w.text()).toContain('Passport not found')
  })
})

describe('PublishPanel', () => {
  const state = { draftRevision: 3, hasUnpublishedChanges: true, passport: null, activeJob: null, lastJob: null, versions: [] }

  function mountPanel(role: string, extra: Record<string, unknown> = {}) {
    const auth = useAuthStore()
    auth.me = { id: 'u', email: 'x@demo-furniture.example', fullName: 'X', memberships: [{ organizationId: 'o', organizationName: 'O', organizationIdentifier: 'ORG', role }] }
    const { plugins: p } = plugins()
    return mount(PublishPanel, {
      props: { productId: 'p1', draftRevision: 3, ready: true, hasUnsavedChanges: false, archived: false, ...extra },
      global: { plugins: p },
    })
  }

  it('blocks editors and unsaved drafts with a reason', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(200, state)))
    const editor = mountPanel('EDITOR')
    await flushPromises()
    expect(editor.text()).toContain('Only owners and publishers can publish.')
    expect(editor.get('button.tp-btn-primary').attributes('disabled')).toBeDefined()
    const unsaved = mountPanel('OWNER', { hasUnsavedChanges: true })
    await flushPromises()
    expect(unsaved.text()).toContain('Save your changes first.')
  })

  it('shows progress, not success, while the job is running', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(200, {
      ...state, activeJob: { id: 'j', status: 'PROCESSING', kind: 'CREATE', passportVersion: 1, checksum: 'a', errorCode: null, errorDetail: null, createdAt: '', startedAt: null, finishedAt: null },
    })))
    const w = mountPanel('PUBLISHER')
    await flushPromises()
    expect(w.text()).toContain('Publishing version 1')
    expect(w.text()).not.toContain('is published and verified')
  })

  const job = (status: string, errorCode: string | null) => ({
    id: 'j', status, kind: 'CREATE', passportVersion: 1, checksum: 'a', errorCode, errorDetail: null,
    createdAt: '', startedAt: null, finishedAt: null,
  })

  it('explains a FAILED publication in plain language and allows a new attempt', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(200, { ...state, lastJob: job('FAILED', 'REGISTRY_UNAVAILABLE') })))
    const w = mountPanel('OWNER')
    await flushPromises()
    expect(w.get('[role="alert"]').text()).toContain('Version 1 was not published')
    expect(w.text()).toContain('The registry was not reachable. Nothing was registered.')
    expect(w.get('button.tp-btn-primary').attributes('disabled')).toBeUndefined()
  })

  it('UNKNOWN outcome blocks publishing and offers the registry check, never a silent retry', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(200, { ...state, activeJob: job('UNKNOWN', 'AMBIGUOUS_WRITE') })))
    const w = mountPanel('OWNER')
    await flushPromises()
    expect(w.get('[role="alert"]').text()).toContain('We could not confirm the outcome')
    expect(w.text()).toContain('Check the registry')
    expect(w.get('button.tp-btn-primary').attributes('disabled')).toBeDefined()
  })
})

describe('formatDate (Albanian written explicitly, UI audit F-12)', () => {
  it('formats sq with Albanian month names and 24 h time, en with Intl', async () => {
    const { formatDate } = await import('@/features/dates')
    expect(formatDate('2026-12-08T00:00:00Z', 'date', 'sq')).toBe('8 dhjetor 2026')
    expect(formatDate(new Date(2026, 0, 5, 9, 7), 'short', 'sq')).toBe('5 janar 2026, 09:07')
    expect(formatDate('2026-12-08T00:00:00Z', 'date', 'en')).toBe('December 8, 2026')
    expect(formatDate('not a date', 'short', 'sq')).toBe('')
  })
})
