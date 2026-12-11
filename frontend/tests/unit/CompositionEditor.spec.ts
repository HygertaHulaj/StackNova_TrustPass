import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { ref } from 'vue'
import CompositionEditor from '@/components/CompositionEditor.vue'
import { emptyMaterial, type MaterialRow } from '@/features/products/form'
import { i18n } from '@/i18n'

function setup() {
  i18n.global.locale.value = 'en'
  const rows = ref<MaterialRow[]>([emptyMaterial()])
  const w = mount(CompositionEditor, {
    props: { modelValue: rows.value, 'onUpdate:modelValue': (v: MaterialRow[]) => (rows.value = v), errorFor: () => undefined },
    global: { plugins: [i18n] },
  })
  return { w, rows }
}

describe('CompositionEditor', () => {
  it('shows a live total that updates as shares are typed', async () => {
    const { w } = setup()
    await w.get('#m-pct-0').setValue('60')
    expect(w.get('[data-testid=composition-total]').text()).toContain('60 %')
    expect(w.get('[data-testid=composition-total]').text()).toContain('40 % missing')
    await w.get('button.tp-btn-secondary.mt-3').trigger('click') // add row
    await w.get('#m-pct-1').setValue('50,5')
    expect(w.get('[data-testid=composition-total]').text()).toContain('10.5 % too much')
  })

  it('fills the remainder and reaches exactly 100 %', async () => {
    const { w, rows } = setup()
    await w.get('#m-pct-0').setValue('70')
    await w.get('button.tp-btn-secondary.mt-3').trigger('click')
    const fillButtons = w.findAll('button').filter((b) => b.text() === 'Fill rest')
    await fillButtons[1]!.trigger('click') // second row
    expect(rows.value[1]?.percent).toBe('30')
    expect(w.get('[data-testid=composition-total]').text()).toContain('complete')
  })
})
