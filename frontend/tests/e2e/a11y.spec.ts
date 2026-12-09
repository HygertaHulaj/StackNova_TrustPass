/** Keyboard and semantics checks (WCAG 2.2 AA subset, T-B05) on the real stack. Not a full audit. */
import { expect, test } from '@playwright/test'
import { demoPassword, loadState, user } from './helpers'

test('keyboard only: skip link, visible focus, sign in with Tab and Enter', async ({ page }) => {
  await page.goto('/login')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible() // SPA mounted before the first Tab
  await page.keyboard.press('Tab')
  const skip = page.getByRole('link', { name: /Skip to content|Kalo te përmbajtja/ })
  await expect(skip).toBeFocused()
  await expect(skip).toBeInViewport()
  // focus indicator is drawn (3 px outline from main.css), WCAG 2.4.7
  await page.getByLabel(/Email/).focus()
  await page.keyboard.press('Shift+Tab')
  await page.keyboard.press('Tab')
  const outline = await page.getByLabel(/Email/).evaluate((el) => getComputedStyle(el).outlineWidth)
  expect(parseFloat(outline)).toBeGreaterThanOrEqual(2)
  await page.keyboard.type(user('owner'))
  await page.keyboard.press('Tab')
  await page.keyboard.type(demoPassword())
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/\/app\/dashboard/)
})

test('public passport: one h1, ordered headings, status announced, lang follows the switcher', async ({ page }) => {
  const { path } = loadState()
  await page.goto(path)
  await expect(page.getByTestId('verify-result').first()).toBeVisible({ timeout: 30_000 })
  const levels = await page.locator('main h1, main h2, main h3').evaluateAll((hs) => hs.map((h) => Number(h.tagName[1])))
  expect(levels.filter((l) => l === 1)).toHaveLength(1)
  expect(levels[0]).toBe(1)
  for (let i = 1; i < levels.length; i++) expect(levels[i]! - levels[i - 1]!).toBeLessThanOrEqual(1)
  await expect(page.getByTestId('verify-result').first()).toHaveAttribute('role', 'status')
  await page.getByRole('button', { name: 'Shqip' }).click()
  await expect(page.locator('html')).toHaveAttribute('lang', 'sq')
  await expect(page.getByRole('button', { name: 'Shqip' })).toHaveAttribute('aria-pressed', 'true')
  // every image has a text alternative
  expect(await page.locator('img:not([alt])').count()).toBe(0)
})

test('editor: every form control has a label', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel(/Email/).fill(user('owner'))
  await page.getByLabel(/Password|Fjalëkalimi/).fill(demoPassword())
  await page.keyboard.press('Enter')
  await page.goto('/app/products/new')
  const unlabeled = await page.locator('input, select, textarea').evaluateAll((els) =>
    els.filter((e) => !(e as HTMLInputElement).labels?.length && !e.getAttribute('aria-label')).map((e) => e.id))
  expect(unlabeled).toEqual([])
})
