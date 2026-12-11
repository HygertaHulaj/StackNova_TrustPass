import { describe, expect, it } from 'vitest'
import { expiryState, normalizePublicId, sha256Hex, toBase64 } from '@/features/passport/evidence'

describe('evidence helpers', () => {
  it('derives the expiry state from the reader date', () => {
    const today = new Date(2026, 11, 10)
    expect(expiryState(undefined, today)).toBe('none')
    expect(expiryState('2026-12-09', today)).toBe('expired')
    expect(expiryState('2026-12-10', today)).toBe('valid')
    expect(expiryState('2027-01-01', today)).toBe('valid')
  })

  it('normalises passport IDs and URLs', () => {
    expect(normalizePublicId(' tp-7q2m9x4k1d ')).toBe('TP-7Q2M9X4K1D')
    expect(normalizePublicId('http://192.168.1.5:8080/p/TP-7Q2M9X4K1D')).toBe('TP-7Q2M9X4K1D')
    expect(normalizePublicId('TP-123')).toBeNull()
    expect(normalizePublicId('TP-ILOU000000')).toBeNull() // Crockford base32 excludes I, L, O, U
  })

  it('hashes and encodes files like the backend', async () => {
    const data = new TextEncoder().encode('abc').buffer as ArrayBuffer
    expect(await sha256Hex(data)).toBe('ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
    expect(toBase64(data)).toBe('YWJj')
  })
})

describe('certificateState', () => {
  it('flags certificates that expire within 60 days', async () => {
    const { certificateState } = await import('@/features/passport/evidence')
    const today = new Date(2026, 11, 10)
    expect(certificateState('2026-12-01', today)).toBe('expired')
    expect(certificateState('2027-01-15', today)).toBe('expiring')
    expect(certificateState('2027-06-01', today)).toBe('valid')
    expect(certificateState(null, today)).toBe('none')
  })
})
