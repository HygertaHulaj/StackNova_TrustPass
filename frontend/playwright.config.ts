/**
 * End-to-end tests (T-B05) against the REAL integrated stack (compose.yaml: nginx → API → worker → Compellio
 * Registry → Anvil). Nothing is mocked: publishing creates real TARs on the demo chain.
 *
 *   docker compose up -d --wait            (repository root; seeded once with app.scripts.seed)
 *   npm run e2e                            (E2E_BASE_URL defaults to http://localhost:8080)
 *
 * Uses the installed Google Chrome (channel 'chrome'), so no browser download is needed.
 */
import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 180_000, // a Registry write takes ~5 s, two publishes plus verification per journey
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1, // the Registry accepts one write at a time; tests share the demo chain
  retries: 0, // a retry would publish again: never hide a failure by re-running a real write
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:8080',
    channel: 'chrome',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'journey', testMatch: /journey\.spec\.ts/, use: { ...devices['Desktop Chrome'], channel: 'chrome' } },
    { name: 'access', testMatch: /(access|a11y)\.spec\.ts/, dependencies: ['journey'], use: { ...devices['Desktop Chrome'], channel: 'chrome' } },
    { name: 'mobile', testMatch: /mobile\.spec\.ts/, dependencies: ['journey'], use: { ...devices['Pixel 7'], channel: 'chrome' } },
  ],
})
