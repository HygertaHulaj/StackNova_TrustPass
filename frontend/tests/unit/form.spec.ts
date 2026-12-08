import { describe, expect, it } from 'vitest'
import { dirtySections, emptyForm, fromProduct, toCreate, validate } from '@/features/products/form'
import type { ProductOut } from '@/services/api'

const product: ProductOut = {
  id: '00000000-0000-0000-0000-000000000001', sku: 'TBL-1', gtin: null, modelName: 'Walnut', granularity: 'BATCH',
  batchNumber: 'B-1', serialNumber: null, originCountry: 'XK', manufacturedOn: '2026-11-20', facilityName: 'Hall',
  facilityCity: 'Peja', facilityCountry: 'XK', weightGrams: 32500, warrantyMonths: 24, sparePartsMonths: null,
  attributes: { furnitureType: 'TABLE', dimensionsMm: { width: 1800, depth: 900, height: 750 }, customKey: 'kept' },
  categoryCode: 'furniture', schemaVersion: '1.0.0', status: 'DRAFT', draftRevision: 3,
  materials: [{ position: 0, materialName: 'Walnut', materialCode: null, percentageBasisPoints: 9000, recycledBasisPoints: null, originCountry: null },
    { position: 1, materialName: 'Steel', materialCode: null, percentageBasisPoints: 1000, recycledBasisPoints: 3000, originCountry: 'DE' }],
  translations: [{ language: 'sq', productName: 'Tavolinë', description: null, careInstructions: null, repairInstructions: 'Vaj', recyclingInstructions: null }],
  compositionTotalBasisPoints: 10000, createdAt: '2026-12-08T10:00:00Z', updatedAt: '2026-12-08T10:00:00Z',
}

describe('product form', () => {
  it('round-trips a server product without spurious changes', () => {
    const f = fromProduct(product)
    expect(f.weightKg).toBe('32.5')
    expect(f.materials[1]?.recycledPercent).toBe('30')
    expect(dirtySections(f, fromProduct(product))).toEqual([])
  })

  it('reports only the sections that changed', () => {
    const f = fromProduct(product)
    f.translations.en.productName = 'Walnut table'
    f.materials[0]!.percent = '89'
    expect(dirtySections(f, fromProduct(product)).sort()).toEqual(['en', 'materials'])
  })

  it('preserves attribute keys the UI does not edit', () => {
    const body = toCreate(fromProduct(product))
    expect(body.attributes).toMatchObject({ customKey: 'kept', furnitureType: 'TABLE' })
    expect(body.weightGrams).toBe(32500)
    expect(body.translations).toHaveProperty('sq')
    expect(body.translations).not.toHaveProperty('en') // empty language is not sent
  })

  it('drops blank material rows and uppercases countries', () => {
    const f = emptyForm()
    f.sku = 'A-1'
    f.originCountry = 'xk'
    f.materials = [{ materialName: 'Oak', materialCode: '', percent: '100', recycledPercent: '', originCountry: 'xk' },
      { materialName: '', materialCode: '', percent: '', recycledPercent: '', originCountry: '' }]
    const body = toCreate(f)
    expect(body.originCountry).toBe('XK')
    expect(body.materials).toEqual([{ materialName: 'Oak', materialCode: null, percentageBasisPoints: 10000, recycledBasisPoints: null, originCountry: 'XK' }])
  })

  it('validates what the API would reject', () => {
    const f = emptyForm()
    f.gtin = '123'
    f.weightKg = 'heavy'
    f.materials = [{ materialName: 'Oak', materialCode: '', percent: '80', recycledPercent: '', originCountry: '' },
      { materialName: '', materialCode: '', percent: '30', recycledPercent: '', originCountry: '' }]
    const fields = validate(f).map((e) => `${e.field}:${e.key}`)
    expect(fields).toEqual(expect.arrayContaining(['sku:required', 'gtin:gtinFormat', 'weightKg:positiveNumber',
      'materials.1.materialName:required', 'materials:compositionOver']))
  })
})
