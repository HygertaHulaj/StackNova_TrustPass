import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'
import { i18n } from '@/i18n'

describe('LanguageSwitcher', () => {
  it('switches locale, persists it, and exposes pressed state', async () => {
    const w = mount(LanguageSwitcher, { global: { plugins: [i18n] } })
    await w.get('button[lang="sq"]').trigger('click')
    expect(i18n.global.locale.value).toBe('sq')
    expect(localStorage.getItem('trustpass.locale')).toBe('sq')
    expect(w.get('button[lang="sq"]').attributes('aria-pressed')).toBe('true')
    await w.get('button[lang="en"]').trigger('click')
    expect(document.documentElement.lang).toBe('en')
  })
})
