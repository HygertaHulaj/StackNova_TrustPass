/** Brief steps 14–15: anonymous public access works; private pages and APIs are protected (real backend). */
import { expect, test } from '@playwright/test'
import { loadState, signIn } from './helpers'

const STEPS_NAV = 'Steps'

test('anonymous user is sent to sign in for private pages, API answers 401', async ({ page, request }) => {
  await page.goto('/app/products')
  await expect(page).toHaveURL(/\/login\?redirect=/)
  const res = await request.get('/api/v1/products')
  expect(res.status()).toBe(401)
})

test('anonymous user can read a published passport and its verification API', async ({ request }) => {
  const { publicId } = loadState()
  expect((await request.get(`/api/v1/public/passports/${publicId}`)).status()).toBe(200)
  expect((await request.get(`/api/v1/public/passports/TP-0000000000`)).status()).toBe(404)
})

test('viewer cannot publish', async ({ page }) => {
  const { productId } = loadState()
  await signIn(page, 'viewer')
  await page.goto(`/app/products/${productId}`)
  await page.getByRole('navigation', { name: STEPS_NAV }).getByRole('button', { name: /Review/ }).click()
  await expect(page.getByText('Only owners and publishers can publish.')).toBeVisible()
  await expect(page.getByRole('button', { name: /Publish/ }).last()).toBeDisabled()
})

test('another organisation cannot open the product (tenant isolation → not found)', async ({ page }) => {
  const { productId } = loadState()
  await signIn(page, 'owner2')
  await page.goto(`/app/products/${productId}`)
  await expect(page.getByRole('alert')).toContainText('Could not load this product.')
  const res = await page.request.get(`/api/v1/products/${productId}`)
  expect(res.status()).toBe(404)
})

test('unknown passport shows a not-found page', async ({ page }) => {
  await page.goto('/p/TP-0000000000')
  await page.getByRole('button', { name: 'English' }).click()
  await expect(page.getByRole('heading', { name: 'Passport not found' })).toBeVisible()
})
