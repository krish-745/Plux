// usage: node shoot.mjs <base> <outdir> [sid] [only-regex]
// Captures every place at 1440x900 with the system Chrome. Logs console errors and failed /api calls per place.
import { createRequire } from 'node:module'
import { mkdirSync, writeFileSync } from 'node:fs'
const require = createRequire(new URL('../../../frontend/package.json', import.meta.url).pathname)
const { chromium } = require('@playwright/test')

const [base, out, sid = '', only = '.'] = process.argv.slice(2)
mkdirSync(out, { recursive: true })
const PLACES = [
  ['today', '/riffs/today/v3'],
  ['plan', '/riffs/plan/v3'],
  ['arena', '/riffs/arena/v2'],
  ['notebook', '/riffs/notebook/v2'],
  ['you', '/riffs/you/v2'],
  ['cards', '/riffs/cards/v2'],
  ['board', '/mvp#board'],
].filter(([n]) => new RegExp(only).test(n))

const browser = await chromium.launch({ channel: 'chrome', headless: true })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 })
if (process.env.PROOF_CAPTURE_API) {
  let inFlight = 0
  const waiting = []
  await ctx.route(`${base}/api/**`, async (route) => {
    const incoming = new URL(route.request().url())
    if (inFlight >= 3) await new Promise(resolve => waiting.push(resolve))
    inFlight++
    try {
      await route.fulfill({ response: await route.fetch({
        url: process.env.PROOF_CAPTURE_API + incoming.pathname + incoming.search,
        timeout: 30000,
      }) })
    } catch {
      await route.abort().catch(() => {})
    } finally {
      inFlight--
      waiting.shift()?.()
    }
  })
}
const log = {}
for (const [name, path] of PLACES) {
  const page = await ctx.newPage()
  const errs = []
  page.on('console', (m) => { if (m.type() === 'error') errs.push('console: ' + m.text().slice(0, 200)) })
  page.on('response', (r) => { if (r.url().includes('/api/') && r.status() >= 400) errs.push(`api ${r.status()} ${r.url().replace(base, '')}`) })
  const sep = path.includes('#') ? path.replace('#', (sid ? `?sid=${sid}` : '') + '#') : path + (sid ? `?sid=${sid}` : '')
  try {
    await page.goto(base + sep, { waitUntil: 'domcontentloaded', timeout: 60000 })
    await page.getByText('Loading', { exact: true }).first().waitFor({ state: 'hidden', timeout: 15000 }).catch(() => {})
    if (name === 'plan') {
      await page.getByRole('button', { name: /^This week/ }).first().waitFor({timeout: 16000}).catch(() => {})
      const retry = page.getByRole('button', { name: 'Retry', exact: true })
      if (await retry.isVisible()) await retry.click({timeout: 5000}).catch(() => {})
      await page.getByRole('button', { name: /^This week/ }).first().waitFor({timeout: 16000}).catch(() => {})
    }
    if (name === 'arena') await page.getByText('Reading your record', {exact:true}).first().waitFor({state:'hidden',timeout:25000}).catch(() => {})
    await page.waitForTimeout(Number(process.env.PROOF_SETTLE_MS ?? 2500))
    await page.screenshot({ path: `${out}/${name}.png` })
    await page.screenshot({ path: `${out}/${name}-full.png`, fullPage: true })
    const text = (await page.evaluate(() => document.body.innerText)).slice(0, 4000)
    writeFileSync(`${out}/${name}.txt`, `URL ${page.url()}\n\n${text}`)
    if (name === 'plan') {
      for (const v of (process.env.PROOF_PLAN_VIEWS ?? 'This week,Semester,Degree,Goals,Exams,Every card,History').split(',')) {
        try {
          const ex = page.getByText(v, { exact: true }).first()
          if (await ex.count()) await ex.click({ timeout: 4000, force: true })
          else await page.locator('button,a,[role=tab]', { hasText: v }).first().click({ timeout: 4000, force: true })
          await page.waitForTimeout(1500)
          const caseNo = Number(out.match(/\/case(\d+)\//)?.[1])
          if (v === 'Semester' && [2, 4].includes(caseNo)) {
            await page.getByRole('button', { name: 'Every semester', exact: true }).click({timeout: 7000}).catch(() => {})
            const semester = caseNo === 2 ? (sid === 'C011' ? 7 : 4) : ({N01: 7, C011: 7, S037: 6})[sid]
            await page.locator('.pls-term').filter({has:page.getByText('Sem ' + semester, {exact:true})}).first().scrollIntoViewIfNeeded({timeout:5000}).catch(() => {})
            await page.waitForTimeout(750)
          }
          const f = v.toLowerCase().replace(/ /g, '-')
          await page.screenshot({ path: `${out}/plan-${f}.png` })
          writeFileSync(`${out}/plan-${f}.txt`, (await page.evaluate(() => document.body.innerText)).slice(0, 3000))
          await page.keyboard.press('Escape').catch(() => {})
        } catch (e) { errs.push(`plan view ${v}: ` + String(e).slice(0, 120)) }
      }
    }
  } catch (e) { errs.push('shoot: ' + String(e).slice(0, 200)) }
  log[name] = errs
  await page.close()
}
writeFileSync(`${out}/errors.json`, JSON.stringify(log, null, 1))
await browser.close()
console.log(JSON.stringify(Object.fromEntries(Object.entries(log).map(([k, v]) => [k, v.length]))))
