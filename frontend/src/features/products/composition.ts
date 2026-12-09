/** Percentages are edited as text (comma or dot) and stored as integer basis points: 10000 = 100 %. */
export const FULL = 10000

/** Returns null for empty or invalid input, or for more than two decimals. */
export function percentToBp(value: string): number | null {
  const t = value.trim().replace(',', '.')
  if (t === '' || !/^\d+(\.\d{1,2})?$/.test(t)) return null
  return Math.round(Number(t) * 100)
}

export function bpToPercent(bp: number | null | undefined): string {
  return bp == null ? '' : String(bp / 100)
}

export type CompositionState = 'empty' | 'under' | 'exact' | 'over'

export function totalBp(percents: string[]): number {
  return percents.reduce((sum, p) => sum + (percentToBp(p) ?? 0), 0)
}

export function compositionState(total: number, rows: number): CompositionState {
  if (rows === 0 || total === 0) return 'empty'
  return total === FULL ? 'exact' : total < FULL ? 'under' : 'over'
}
