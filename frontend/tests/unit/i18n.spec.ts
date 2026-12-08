import { describe, expect, it } from 'vitest'
import en from '@/locales/en.json'
import sq from '@/locales/sq.json'

function keys(obj: Record<string, unknown>, prefix = ''): string[] {
  return Object.entries(obj).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keys(v as Record<string, unknown>, `${prefix}${k}.`) : [`${prefix}${k}`],
  )
}

describe('locales', () => {
  it('Albanian and English define exactly the same keys', () => {
    expect(keys(sq).sort()).toEqual(keys(en).sort())
  })
})
