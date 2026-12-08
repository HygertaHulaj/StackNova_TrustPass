import { describe, expect, it } from 'vitest'
import { bpToPercent, compositionState, percentToBp, totalBp } from '@/features/products/composition'

describe('composition', () => {
  it('parses dot and comma decimals into basis points', () => {
    expect(percentToBp('85')).toBe(8500)
    expect(percentToBp('12,5')).toBe(1250)
    expect(percentToBp(' 0.01 ')).toBe(1)
    expect(percentToBp('33.33')).toBe(3333)
  })

  it('rejects empty, negative, non-numeric and over-precise input', () => {
    for (const v of ['', 'abc', '-5', '1.234', '1e2']) expect(percentToBp(v)).toBeNull()
  })

  it('sums with integer arithmetic (no float drift)', () => {
    expect(totalBp(['33.33', '33.33', '33.34'])).toBe(10000)
    expect(totalBp(['0.1', '0.2', '99.7'])).toBe(10000)
  })

  it('classifies the total', () => {
    expect(compositionState(0, 0)).toBe('empty')
    expect(compositionState(9999, 2)).toBe('under')
    expect(compositionState(10000, 2)).toBe('exact')
    expect(compositionState(10001, 2)).toBe('over')
    expect(bpToPercent(1250)).toBe('12.5')
  })
})
