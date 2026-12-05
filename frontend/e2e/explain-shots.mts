/**
 * Shots of the composed (explain) lessons on the mock Board, one per layout template, at 1440x900.
 *   node e2e/explain-shots.mts [outDir]    (dev server on BASE, default http://localhost:5195)
 */
import { chromium } from '@playwright/test'

const base = process.env.BASE ?? 'http://localhost:5195'
const out = process.argv[2] ?? '/tmp/board-p1s/look'
const shots: [string, string, string][] = [
  ['dns-chain', 'dns_lookup', 'fig'],
  ['dns-compare', 'dns_lookup', 'again'],
  ['tree', 'dns_tree', 'fig'],
  ['grid', 'dns_records', 'fig'],
  ['axis', 'dns_speed', 'fig'],
  ['stack', 'dns_steps', 'fig']
]

const browser = await chromium.launch({ channel: 'chrome' })
for (const [name, skill, fig] of shots) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  await page.goto(`${base}/mvp?mock#board/${skill}`)
  await page.waitForSelector(`[data-compose="${fig}"] .bk`, { state: 'attached', timeout: 60_000 })
  await page.waitForTimeout(1200)
  const scale = await page.locator(`[data-compose="${fig}"]`).getAttribute('data-scale')
  await page.screenshot({ path: `${out}/explain-${name}.png` })
  console.log(name, 'scale', scale)
  await page.close()
}
await browser.close()
