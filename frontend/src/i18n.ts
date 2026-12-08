import { createI18n } from 'vue-i18n'
import en from './locales/en.json'
import sq from './locales/sq.json'

export const SUPPORTED_LOCALES = ['sq', 'en'] as const
export type Locale = (typeof SUPPORTED_LOCALES)[number]
const STORAGE_KEY = 'trustpass.locale'

export function initialLocale(): Locale {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved === 'sq' || saved === 'en') return saved
  return navigator.language.toLowerCase().startsWith('sq') ? 'sq' : 'en'
}

export const i18n = createI18n({
  legacy: false,
  locale: initialLocale(),
  fallbackLocale: 'en',
  messages: { en, sq },
  datetimeFormats: {
    en: { short: { dateStyle: 'medium', timeStyle: 'short' }, date: { dateStyle: 'long', timeZone: 'UTC' } },
    sq: { short: { dateStyle: 'medium', timeStyle: 'short' }, date: { dateStyle: 'long', timeZone: 'UTC' } },
  },
})

export function setLocale(locale: Locale): void {
  i18n.global.locale.value = locale
  localStorage.setItem(STORAGE_KEY, locale)
  document.documentElement.lang = locale
}
