import { defineConfig } from '@playwright/test'

const port = Number(process.env.FUNDA_E2E_PORT ?? 5291)
const baseURL = `http://localhost:${port}`

export default defineConfig({
  testDir: '.',
  testMatch: '*.e2e.mts',
  outputDir: './out/results',
  timeout: 600_000,
  expect: { timeout: 60_000 },
  workers: 2,
  reporter: [['list'], ['json', { outputFile: './out/report.json' }]],
  use: {
    baseURL,
    channel: 'chrome',
    viewport: { width: 1440, height: 900 },
    serviceWorkers: 'block',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure'
  },
  webServer: {
    command: `NEXT_TELEMETRY_DISABLED=1 next dev --webpack -H localhost -p ${port}`,
    cwd: '..',
    url: `${baseURL}/mvp`,
    timeout: 180_000,
    reuseExistingServer: process.env.FUNDA_E2E_REUSE_SERVER === '1'
  }
})
