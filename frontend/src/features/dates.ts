/**
 * Locale-aware dates. Albanian is formatted explicitly: Chrome's bundled ICU has no Albanian month names
 * (it renders "8 M12 2026" or falls back to English), so `Intl` cannot be trusted for `sq` (UI audit F-12).
 * 'short' = local date and time; 'date' = calendar date in UTC (manufacturing dates carry no time zone).
 */
import { useI18n } from 'vue-i18n'

const SQ_MONTHS = ['janar', 'shkurt', 'mars', 'prill', 'maj', 'qershor', 'korrik', 'gusht', 'shtator', 'tetor', 'nëntor', 'dhjetor']
const pad = (n: number) => String(n).padStart(2, '0')

export type DateKind = 'short' | 'date'

export function formatDate(value: string | Date, kind: DateKind, locale: string): string {
  const d = typeof value === 'string' ? new Date(value) : value
  if (Number.isNaN(d.getTime())) return ''
  if (locale === 'sq') {
    if (kind === 'date') return `${d.getUTCDate()} ${SQ_MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`
    return `${d.getDate()} ${SQ_MONTHS[d.getMonth()]} ${d.getFullYear()}, ${pad(d.getHours())}:${pad(d.getMinutes())}`
  }
  const opts: Intl.DateTimeFormatOptions =
    kind === 'date' ? { dateStyle: 'long', timeZone: 'UTC' } : { dateStyle: 'medium', timeStyle: 'short' }
  return new Intl.DateTimeFormat(locale, opts).format(d)
}

/** `fd(value, 'short')` in templates; follows the selected UI language. */
export function useDates(): { fd: (value: string | Date, kind: DateKind) => string } {
  const { locale } = useI18n()
  return { fd: (value, kind) => formatDate(value, kind, locale.value) }
}
