/** Helpers for rendering a passport payload (schema v1) in the reader's language. */
export type Localized = { en?: string; sq?: string } | undefined

export function pickText(value: Localized, locale: string): string | undefined {
  if (!value) return undefined
  return (locale === 'sq' ? value.sq ?? value.en : value.en ?? value.sq) ?? undefined
}

/** XK is a user-assigned code (IDENTIFIER_STRATEGY.md); some Intl data sets do not name it. */
export function countryName(code: string | undefined, locale: string): string {
  if (!code) return ''
  if (code === 'XK') return locale === 'sq' ? 'Kosova' : 'Kosovo'
  try {
    return new Intl.DisplayNames([locale, 'en'], { type: 'region' }).of(code) ?? code
  } catch {
    return code
  }
}

export function shortHash(hex: string | null | undefined): string {
  return hex ? `${hex.slice(0, 10)}…${hex.slice(-6)}` : '—'
}

export const VERIFY_TONE: Record<string, 'ok' | 'bad' | 'warn'> = {
  VERIFIED: 'ok',
  MISMATCH: 'bad',
  NOT_REGISTERED: 'bad',
  INVALID_PROOF: 'bad',
  UNAVAILABLE: 'warn',
}
