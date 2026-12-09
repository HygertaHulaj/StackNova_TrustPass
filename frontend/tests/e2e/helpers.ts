import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, type Page } from '@playwright/test'

const here = dirname(fileURLToPath(import.meta.url))
const STATE = resolve(here, '../../playwright/.state.json')

/** Synthetic demo password: E2E_PASSWORD, else SEED_DEMO_PASSWORD from the repository .env. Never logged. */
export function demoPassword(): string {
  if (process.env.E2E_PASSWORD) return process.env.E2E_PASSWORD
  const env = readFileSync(resolve(here, '../../../.env'), 'utf-8')
  const line = env.split(/\r?\n/).find((l) => l.startsWith('SEED_DEMO_PASSWORD='))
  if (!line) throw new Error('Set E2E_PASSWORD or SEED_DEMO_PASSWORD in .env')
  return line.slice('SEED_DEMO_PASSWORD='.length).split('#')[0]!.trim()
}

export const user = (local: 'owner' | 'editor' | 'viewer' | 'owner2') => `${local}@demo-furniture.example`

export async function signIn(page: Page, local: Parameters<typeof user>[0]): Promise<void> {
  await page.goto('/login')
  await page.getByRole('button', { name: 'English' }).click()
  await page.getByLabel('Email').fill(user(local))
  await page.getByLabel('Password').fill(demoPassword())
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/app\/dashboard/)
}

export type JourneyState = { productId: string; publicId: string; path: string }
export function saveState(s: JourneyState): void {
  mkdirSync(dirname(STATE), { recursive: true })
  writeFileSync(STATE, JSON.stringify(s))
}
export function loadState(): JourneyState {
  return JSON.parse(readFileSync(STATE, 'utf-8')) as JourneyState
}

/** No horizontal scrolling at the current viewport (WCAG 1.4.10 Reflow). */
export async function expectNoHorizontalOverflow(page: Page): Promise<void> {
  const { scroll, client } = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth,
  }))
  expect(scroll, 'page scrolls horizontally').toBeLessThanOrEqual(client)
}
