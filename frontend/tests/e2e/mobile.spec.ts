/** Brief step 13: phone viewport (Pixel 7 emulation) and 320 px reflow on the real public passport. */
import { expect, test } from '@playwright/test'
import { expectNoHorizontalOverflow, loadState, signIn } from './helpers'

test('public passport on a phone: verified, no horizontal scroll, QR and language switch usable', async ({ page }) => {
  const { path } = loadState()
  await page.goto(path)
  await page.getByRole('button', { name: 'English' }).click()
  await expect(page.getByTestId('verify-result').first()).toContainText('Verified', { timeout: 30_000 })
  await expectNoHorizontalOverflow(page)
  await page.getByTestId('verify-result').first().getByText('Technical details').click()
  await expectNoHorizontalOverflow(page) // long hashes must wrap
  await page.getByRole('button', { name: 'Open the test' }).click()
  await expectNoHorizontalOverflow(page)
  await expect(page.getByRole('img', { name: /QR code/ })).toBeVisible()
  const box = await page.getByRole('button', { name: 'Shqip' }).boundingBox()
  expect(box!.height).toBeGreaterThanOrEqual(24) // WCAG 2.5.8 target size
})

for (const width of [320, 375, 390, 430, 768]) {
  test(`reflow at ${width} px: public passport and editor`, async ({ page }) => {
    const { path, productId } = loadState()
    await page.setViewportSize({ width, height: 800 })
    await page.goto(path)
    await expect(page.getByTestId('verify-result').first()).toBeVisible({ timeout: 30_000 })
    await expectNoHorizontalOverflow(page)
    await signIn(page, 'owner')
    await expectNoHorizontalOverflow(page)
    await page.goto(`/app/products/${productId}`)
    await page.getByRole('button', { name: /Review/ }).click()
    await expect(page.getByRole('table')).toBeVisible()
    await expectNoHorizontalOverflow(page)
    await page.getByRole('button', { name: 'Shqip' }).click() // Albanian labels are longer
    await expectNoHorizontalOverflow(page)
    await page.goto('/app/products')
    await expectNoHorizontalOverflow(page)
    await page.getByRole('button', { name: 'English' }).click()
  })
}
