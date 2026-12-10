/** Evidence documents (complianceEvidence, schema v1) and public passport IDs. */

export const MAX_EVIDENCE_BYTES = 4 * 1024 * 1024
export const EVIDENCE_TYPES = ['CERTIFICATE', 'TEST_REPORT', 'DECLARATION', 'MANUAL', 'OTHER'] as const
export type EvidenceType = (typeof EVIDENCE_TYPES)[number]

export interface PublicEvidence {
  documentType: EvidenceType
  title: string
  issuer: string
  certificateNumber?: string
  issueDate?: string
  expiryDate?: string
  sha256: string
  reviewStatus: 'SELF_DECLARED' | 'REVIEWED_BY_PLATFORM'
}

/** Validity on the reader's current date, compared as ISO dates (YYYY-MM-DD) so time zones cannot shift it. */
export function expiryState(expiryDate: string | null | undefined, today: Date = new Date()): 'none' | 'valid' | 'expired' {
  if (!expiryDate) return 'none'
  const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
  return expiryDate < iso ? 'expired' : 'valid'
}

/** Accepts "tp-abc…", spaces or a pasted passport URL; returns the canonical TP-XXXXXXXXXX or null. */
export function normalizePublicId(input: string): string | null {
  const match = input.trim().toUpperCase().match(/TP-[0-9A-HJKMNP-TV-Z]{10}/)
  return match ? match[0] : null
}

export async function sha256Hex(data: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', data)
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('')
}

export function toBase64(data: ArrayBuffer): string {
  const bytes = new Uint8Array(data)
  let binary = ''
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  return btoa(binary)
}

export type CertificateState = 'expired' | 'expiring' | 'valid' | 'none'

/** Like expiryState, plus "expiring" within `days` (default 60) so owners can renew in time. */
export function certificateState(expiryDate: string | null | undefined, today: Date = new Date(), days = 60): CertificateState {
  const base = expiryState(expiryDate, today)
  if (base !== 'valid') return base
  const soon = new Date(today.getFullYear(), today.getMonth(), today.getDate() + days)
  return expiryState(expiryDate, soon) === 'expired' ? 'expiring' : 'valid'
}
