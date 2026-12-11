/**
 * Editable product draft. Inputs are kept as strings (exactly what the user typed) and converted to the API
 * contract only on save, so switching wizard steps never loses or reformats input.
 */
import type { Language, MaterialIn, ProductCreate, ProductOut, ProductUpdate, TranslationIn } from '@/services/api'
import { bpToPercent, FULL, percentToBp, totalBp } from './composition'

export const LANGS: Language[] = ['sq', 'en']
export const GRANULARITIES = ['ITEM', 'BATCH', 'MODEL'] as const
export const FURNITURE_TYPES = ['TABLE', 'CHAIR', 'BED', 'CABINET', 'SOFA', 'SHELF', 'DOOR', 'OTHER'] as const
type Granularity = (typeof GRANULARITIES)[number]
type TriState = '' | 'yes' | 'no'

export interface MaterialRow {
  materialName: string
  materialCode: string
  percent: string
  recycledPercent: string
  originCountry: string
}

export interface TranslationForm {
  productName: string
  description: string
  careInstructions: string
  repairInstructions: string
  recyclingInstructions: string
}

export interface ProductForm {
  sku: string
  gtin: string
  modelName: string
  granularity: Granularity
  batchNumber: string
  serialNumber: string
  originCountry: string
  manufacturedOn: string
  facilityName: string
  facilityCity: string
  facilityCountry: string
  weightKg: string
  warrantyMonths: string
  sparePartsMonths: string
  furnitureType: string
  widthMm: string
  depthMm: string
  heightMm: string
  woodSpecies: string
  surfaceFinish: string
  disassemblable: TriState
  assemblyRequired: TriState
  /** Attribute keys this UI does not edit; preserved untouched on save. */
  extraAttributes: Record<string, unknown>
  materials: MaterialRow[]
  translations: Record<Language, TranslationForm>
}

const TEXT_KEYS = ['productName', 'description', 'careInstructions', 'repairInstructions', 'recyclingInstructions'] as const
const EDITED_ATTRS = ['furnitureType', 'dimensionsMm', 'woodSpecies', 'surfaceFinish', 'disassemblable', 'assemblyRequired']

const str = (v: unknown): string => (v == null ? '' : String(v))
const orNull = (v: string): string | null => (v.trim() === '' ? null : v.trim())
const upperOrNull = (v: string): string | null => orNull(v)?.toUpperCase() ?? null
const tri = (v: unknown): TriState => (v === true ? 'yes' : v === false ? 'no' : '')

/** Empty → null; otherwise a number (NaN when invalid, caught by validate()). */
function intOrNull(v: string): number | null {
  const t = v.trim()
  if (t === '') return null
  return /^\d+$/.test(t) ? Number(t) : Number.NaN
}

function kgToGrams(v: string): number | null {
  const t = v.trim().replace(',', '.')
  if (t === '') return null
  return /^\d+(\.\d{1,3})?$/.test(t) ? Math.round(Number(t) * 1000) : Number.NaN
}

export function emptyTranslation(): TranslationForm {
  return { productName: '', description: '', careInstructions: '', repairInstructions: '', recyclingInstructions: '' }
}

export function emptyMaterial(): MaterialRow {
  return { materialName: '', materialCode: '', percent: '', recycledPercent: '', originCountry: '' }
}

export function emptyForm(): ProductForm {
  return {
    sku: '', gtin: '', modelName: '', granularity: 'ITEM', batchNumber: '', serialNumber: '',
    originCountry: 'XK', manufacturedOn: '', facilityName: '', facilityCity: '', facilityCountry: 'XK',
    weightKg: '', warrantyMonths: '', sparePartsMonths: '', furnitureType: '', widthMm: '', depthMm: '', heightMm: '',
    woodSpecies: '', surfaceFinish: '', disassemblable: '', assemblyRequired: '', extraAttributes: {},
    materials: [emptyMaterial()], translations: { sq: emptyTranslation(), en: emptyTranslation() },
  }
}

export function fromProduct(p: ProductOut): ProductForm {
  const a = (p.attributes ?? {}) as Record<string, unknown>
  const dims = (a.dimensionsMm ?? {}) as Record<string, unknown>
  const extra = Object.fromEntries(Object.entries(a).filter(([k]) => !EDITED_ATTRS.includes(k)))
  const translations = { sq: emptyTranslation(), en: emptyTranslation() }
  for (const t of p.translations) {
    for (const k of TEXT_KEYS) translations[t.language][k] = str(t[k])
  }
  return {
    sku: p.sku, gtin: str(p.gtin), modelName: str(p.modelName), granularity: p.granularity,
    batchNumber: str(p.batchNumber), serialNumber: str(p.serialNumber), originCountry: str(p.originCountry),
    manufacturedOn: str(p.manufacturedOn), facilityName: str(p.facilityName), facilityCity: str(p.facilityCity),
    facilityCountry: str(p.facilityCountry), weightKg: p.weightGrams == null ? '' : String(p.weightGrams / 1000),
    warrantyMonths: str(p.warrantyMonths), sparePartsMonths: str(p.sparePartsMonths),
    furnitureType: str(a.furnitureType), widthMm: str(dims.width), depthMm: str(dims.depth), heightMm: str(dims.height),
    woodSpecies: Array.isArray(a.woodSpecies) ? a.woodSpecies.join(', ') : '', surfaceFinish: str(a.surfaceFinish),
    disassemblable: tri(a.disassemblable), assemblyRequired: tri(a.assemblyRequired), extraAttributes: extra,
    materials: p.materials.map((m) => ({
      materialName: m.materialName, materialCode: str(m.materialCode), percent: bpToPercent(m.percentageBasisPoints),
      recycledPercent: bpToPercent(m.recycledBasisPoints), originCountry: str(m.originCountry),
    })),
    translations,
  }
}

export function toAttributes(f: ProductForm): Record<string, unknown> {
  const a: Record<string, unknown> = { ...f.extraAttributes }
  if (f.furnitureType) a.furnitureType = f.furnitureType
  if ([f.widthMm, f.depthMm, f.heightMm].some((v) => v.trim() !== '')) {
    a.dimensionsMm = { width: intOrNull(f.widthMm), depth: intOrNull(f.depthMm), height: intOrNull(f.heightMm) }
  }
  const species = [...new Set(f.woodSpecies.split(',').map((s) => s.trim()).filter(Boolean))]
  if (species.length) a.woodSpecies = species
  if (orNull(f.surfaceFinish)) a.surfaceFinish = f.surfaceFinish.trim()
  if (f.disassemblable) a.disassemblable = f.disassemblable === 'yes'
  if (f.assemblyRequired) a.assemblyRequired = f.assemblyRequired === 'yes'
  return a
}

export function toFields(f: ProductForm) {
  return {
    sku: f.sku.trim(), gtin: orNull(f.gtin), modelName: orNull(f.modelName), granularity: f.granularity,
    batchNumber: orNull(f.batchNumber), serialNumber: orNull(f.serialNumber), originCountry: upperOrNull(f.originCountry),
    manufacturedOn: orNull(f.manufacturedOn), facilityName: orNull(f.facilityName), facilityCity: orNull(f.facilityCity),
    facilityCountry: upperOrNull(f.facilityCountry), weightGrams: kgToGrams(f.weightKg),
    warrantyMonths: intOrNull(f.warrantyMonths), sparePartsMonths: intOrNull(f.sparePartsMonths),
    attributes: toAttributes(f),
  } satisfies Omit<ProductUpdate, 'expectedRevision'>
}

const rowUsed = (m: MaterialRow): boolean => [m.materialName, m.percent, m.recycledPercent].some((v) => v.trim() !== '')

export function toMaterials(f: ProductForm): MaterialIn[] {
  return f.materials.filter(rowUsed).map((m) => ({
    materialName: m.materialName.trim(), materialCode: orNull(m.materialCode),
    percentageBasisPoints: percentToBp(m.percent) ?? 0,
    recycledBasisPoints: m.recycledPercent.trim() === '' ? null : percentToBp(m.recycledPercent),
    originCountry: upperOrNull(m.originCountry),
  }))
}

export function toTranslation(t: TranslationForm): TranslationIn {
  return Object.fromEntries(TEXT_KEYS.map((k) => [k, orNull(t[k])])) as TranslationIn
}

export function toCreate(f: ProductForm): ProductCreate {
  const translations: ProductCreate['translations'] = {}
  for (const lang of LANGS) {
    const t = toTranslation(f.translations[lang])
    if (Object.values(t).some((v) => v != null)) translations[lang] = t
  }
  return { ...toFields(f), materials: toMaterials(f), translations }
}

/** Serialised API payload per independently-saved section; comparing these tells which PUT/PATCH calls a save needs. */
export function sections(f: ProductForm): Record<'fields' | 'materials' | Language, string> {
  return {
    fields: JSON.stringify(toFields(f)),
    materials: JSON.stringify(toMaterials(f)),
    sq: JSON.stringify(toTranslation(f.translations.sq)),
    en: JSON.stringify(toTranslation(f.translations.en)),
  }
}

export function dirtySections(f: ProductForm, saved: ProductForm | null): ('fields' | 'materials' | Language)[] {
  const now = sections(f)
  if (!saved) return ['fields', 'materials', 'sq', 'en']
  const before = sections(saved)
  return (Object.keys(now) as (keyof typeof now)[]).filter((k) => now[k] !== before[k])
}

export interface ClientError {
  field: string
  key: string
}

const COUNTRY = /^[A-Za-z]{2}$/
const SKU = /^[A-Za-z0-9][A-Za-z0-9._\-/]*$/

/** Catches what the API would reject (422) before saving. Publication readiness is the server's job. */
export function validate(f: ProductForm): ClientError[] {
  const e: ClientError[] = []
  const bad = (field: string, key: string) => e.push({ field, key })
  if (!f.sku.trim()) bad('sku', 'required')
  else if (!SKU.test(f.sku.trim())) bad('sku', 'skuFormat')
  if (f.gtin.trim() && !/^(\d{8}|\d{12,14})$/.test(f.gtin.trim())) bad('gtin', 'gtinFormat')
  for (const k of ['originCountry', 'facilityCountry'] as const) {
    if (f[k].trim() && !COUNTRY.test(f[k].trim())) bad(k, 'countryFormat')
  }
  if (f.manufacturedOn && f.manufacturedOn > new Date().toISOString().slice(0, 10)) bad('manufacturedOn', 'futureDate')
  const w = kgToGrams(f.weightKg)
  if (w !== null && (Number.isNaN(w) || w < 1)) bad('weightKg', 'positiveNumber')
  for (const k of ['warrantyMonths', 'sparePartsMonths'] as const) {
    const n = intOrNull(f[k])
    if (n !== null && (Number.isNaN(n) || n > 600)) bad(k, 'months')
  }
  for (const k of ['widthMm', 'depthMm', 'heightMm'] as const) {
    const n = intOrNull(f[k])
    if (n !== null && (Number.isNaN(n) || n < 1)) bad(k, 'positiveInteger')
  }
  f.materials.forEach((m, i) => {
    if (!rowUsed(m)) return
    if (!m.materialName.trim()) bad(`materials.${i}.materialName`, 'required')
    const bp = percentToBp(m.percent)
    if (bp === null || bp < 1 || bp > FULL) bad(`materials.${i}.percent`, 'percent')
    if (m.recycledPercent.trim()) {
      const r = percentToBp(m.recycledPercent)
      if (r === null || r > FULL) bad(`materials.${i}.recycledPercent`, 'percent')
    }
    if (m.originCountry.trim() && !COUNTRY.test(m.originCountry.trim())) bad(`materials.${i}.originCountry`, 'countryFormat')
  })
  if (totalBp(f.materials.map((m) => m.percent)) > FULL) bad('materials', 'compositionOver')
  return e
}
