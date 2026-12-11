/**
 * Manufacturer journey on the REAL stack: sign in → create draft → composition → save → publish (real TAR) →
 * public passport verified on-chain → second version → version history → tamper mismatch → sq/en.
 * Brief steps 1–12 (T-B05). No route is intercepted.
 */
import { expect, test } from '@playwright/test'
import { saveState, signIn } from './helpers'

const STEPS_NAV = 'Steps'

test.describe.configure({ mode: 'serial' })

const sku = `E2E-CHAIR-${Date.now()}`
let productId = ''
let publicPath = ''

test('manufacturer creates, saves and publishes a passport (real Registry)', async ({ page }) => {
  await signIn(page, 'owner')
  await page.getByRole('link', { name: 'Products' }).click()
  await page.getByRole('link', { name: 'New product' }).first().click()

  // Step 1: product
  await page.getByLabel('Product name (English)').fill('E2E oak chair')
  await page.getByLabel('Product name (Shqip)').fill('Karrige lisi E2E')
  await page.getByLabel('SKU (your product code)').fill(sku)
  await page.getByLabel('Serial number').fill(sku)
  await page.getByLabel('Furniture type').selectOption('CHAIR')
  await page.getByLabel('Width').fill('450')
  await page.getByLabel('Depth').fill('520')
  await page.getByLabel('Height').fill('880')
  await page.getByLabel('Weight (kg)').fill('6.5')
  await page.getByLabel('Wood species').fill('Quercus robur')

  // Step 2: origin
  await page.getByRole('navigation', { name: STEPS_NAV }).getByRole('button', { name: /Origin/ }).click()
  await page.getByLabel('Country of origin').fill('XK')
  await page.getByLabel('Manufacturing date').fill('2026-11-20')
  await page.getByLabel('Facility name').fill('E2E workshop (synthetic)')
  await page.getByLabel('Facility city').fill('Prishtinë')
  await page.getByLabel('Facility country').fill('XK')

  // Step 3: composition (live total must reach exactly 100 %)
  await page.getByRole('navigation', { name: STEPS_NAV }).getByRole('button', { name: /Materials/ }).click()
  await page.getByLabel('Material', { exact: true }).first().fill('Oak wood')
  await page.getByLabel('Share (%)').first().fill('92')
  await expect(page.getByTestId('composition-total')).toContainText('8 % missing')
  await page.getByRole('button', { name: /Add material/ }).click()
  await page.getByLabel('Material', { exact: true }).nth(1).fill('Steel screws')
  await page.getByLabel('Share (%)').nth(1).fill('8')
  await expect(page.getByTestId('composition-total')).toContainText('complete')

  // Step 4: circularity
  await page.getByRole('navigation', { name: STEPS_NAV }).getByRole('button', { name: /Care/ }).click()
  await page.getByLabel('Warranty (months)').fill('24')
  await page.getByLabel('Repair instructions (English)').fill('Tighten the screws; re-glue loose joints.')
  await page.getByLabel('Recycling instructions (English)').fill('Separate steel; wood to a wood recycler.')

  // Save draft
  await page.getByRole('button', { name: 'Save draft' }).click()
  await expect(page).toHaveURL(/\/app\/products\/[0-9a-f-]{36}/)
  await expect(page.getByText('All changes saved')).toBeVisible()
  productId = page.url().match(/products\/([0-9a-f-]{36})/)![1]!

  // Step 5: review → publish through the real worker
  await page.getByRole('navigation', { name: STEPS_NAV }).getByRole('button', { name: /Review/ }).click()
  await expect(page.getByText('This draft has everything a passport needs.')).toBeVisible()
  page.once('dialog', (d) => void d.accept())
  await page.getByRole('button', { name: 'Publish passport' }).last().click()
  await expect(page.getByText(/Version 1 is (queued|published)|Publishing version 1/).first()).toBeVisible()
  await expect(page.getByText('Version 1 is published and verified on the blockchain.')).toBeVisible({ timeout: 120_000 })
  const href = await page.getByTestId('publish-success').getByRole('link', { name: /Open the public passport/ }).getAttribute('href')
  publicPath = new URL(href!).pathname
  expect(publicPath).toMatch(/^\/p\/TP-[0-9A-Z]{10}$/)
  saveState({ productId, publicId: publicPath.slice(3), path: publicPath })
})

test('anonymous buyer opens the public passport and sees the real on-chain result', async ({ browser }) => {
  const anon = await browser.newContext() // no cookie
  const page = await anon.newPage()
  await page.goto(publicPath)
  await page.getByRole('button', { name: 'English' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('E2E oak chair')
  const result = page.getByTestId('verify-result').first()
  await expect(result).toContainText('Verified', { timeout: 30_000 })
  await expect(result).toContainText('version 1')
  await result.getByText('Technical details').click()
  await expect(result).toContainText('SHA-256')
  await expect(page.getByRole('img', { name: /QR code/ })).toBeVisible()
  await anon.close()
})

test('lifecycle event is published as version 2', async ({ page }) => {
  await signIn(page, 'owner')
  await page.goto(`/app/products/${productId}`)
  await page.getByRole('navigation', { name: STEPS_NAV }).getByRole('button', { name: /Review/ }).click()
  const events = page.getByRole('region', { name: 'Lifecycle events' })
  await events.getByLabel('Event', { exact: true }).selectOption('INSPECTED')
  await events.getByLabel('Description (English)').fill('Quality inspection before delivery (E2E).')
  await events.getByRole('button', { name: /Add event/ }).click()
  await expect(page.getByText('not published yet')).toBeVisible()
  page.once('dialog', (d) => void d.accept())
  await page.getByRole('button', { name: 'Publish version 2' }).click()
  await expect(page.getByText('Version 2 is published and verified on the blockchain.')).toBeVisible({ timeout: 120_000 })
  await expect(page.getByRole('table')).toContainText('v2')
  await expect(events.getByText('in version 2', { exact: true })).toBeVisible()
})

test('version history, older version still verified, tamper mismatch, language switch', async ({ browser }) => {
  const anon = await browser.newContext()
  const page = await anon.newPage()
  await page.goto(publicPath)
  await page.getByRole('button', { name: 'English' }).click()
  await expect(page.getByText(/Version 2 of 2/)).toBeVisible()
  await expect(page.getByTestId('verify-result').first()).toContainText('Verified', { timeout: 30_000 })
  await expect(page.getByRole('heading', { name: 'Product journey' })).toBeVisible()
  await expect(page.getByText('Quality inspection before delivery (E2E).')).toBeVisible()

  // Version history → v1
  await page.getByRole('button', { name: /View version 1|View/ }).first().click()
  await expect(page).toHaveURL(/version=1/)
  await expect(page.getByText('Older version')).toBeVisible()
  await expect(page.getByTestId('verify-result').first()).toContainText('Verified', { timeout: 30_000 })
  await expect(page.getByTestId('verify-result').first()).toContainText('version 1')

  // Tamper demo on the current version
  await page.goto(publicPath)
  await page.getByRole('button', { name: 'Open the test' }).click()
  await page.getByRole('button', { name: 'Change one material share' }).click()
  await page.getByRole('button', { name: 'Check my copy' }).click()
  const tamper = page.getByTestId('verify-result').last()
  await expect(tamper).toContainText('Does not match', { timeout: 30_000 })
  await expect(tamper).toContainText('composition[0].percentageBasisPoints')
  await expect(page.getByTestId('verify-result').first()).toContainText('Verified') // stored record untouched

  // Albanian
  await page.getByRole('button', { name: 'Shqip' }).click()
  await expect(page.locator('html')).toHaveAttribute('lang', 'sq')
  await expect(page.getByRole('heading', { name: 'Verifikimi në blockchain' })).toBeVisible()
  await expect(page.getByTestId('verify-result').first()).toContainText('E verifikuar')
  await page.getByRole('button', { name: 'English' }).click()
  await expect(page.getByRole('heading', { name: 'Blockchain verification' })).toBeVisible()
  await anon.close()
})
