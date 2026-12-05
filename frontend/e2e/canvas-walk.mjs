import { chromium } from '@playwright/test'
const O = '/tmp/board-p1s/canvas-shots/'
const TAG = process.env.TAG || 'after'
const BASE = 'http://localhost:5198'
const b = await chromium.launch({ channel: 'chrome' })
let bad = 0
for (const [w, h] of [[1440, 900], [1280, 720]].filter(([w]) => !process.env.W || String(w) === process.env.W)) {
  const p = await b.newPage({ viewport: { width: w, height: h } })
  const sz = `${w}x${h}`
  const check = async (n) => {
    const r = await p.evaluate(() => { const c = document.querySelector('.page'); return c ? [c.scrollHeight, c.clientHeight, c.scrollWidth, c.clientWidth] : null })
    const ok = !r || (r[0] <= r[1] + 1 && r[2] <= r[3] + 1)
    if (!ok) bad++
    console.log(sz, n, JSON.stringify(r), ok ? 'ok' : 'SCROLLS')
  }
  const shot = async (n) => { await p.waitForTimeout(700); await p.screenshot({ path: `${O}${TAG}-${sz}-${n}.png` }); await check(n) }
  const click = async (t) => { const el = p.getByRole('button', { name: t, exact: true }).first(); if (await el.isVisible().catch(() => false)) { await el.evaluate((e) => e.click()); return true } return false }
  const open = async (hash, q = '') => {
    await p.goto(`${BASE}/mvp${q}#board`); await p.waitForTimeout(2500)
    const s = p.getByText('Skip', { exact: true }); if (await s.isVisible().catch(() => false)) await s.click()
    await p.waitForTimeout(1500)
    await p.goto(`${BASE}/mvp${q}#${hash}`); await p.waitForTimeout(1500)
  }
  const until = async (sel, ms = 60000) => { try { await p.waitForSelector(sel, { state: 'visible', timeout: ms }); return true } catch { return false } }
  const ONLY = process.env.ONLY || ''
  if (!ONLY || ONLY === 'rec') {
  await open('board/recursion')
  await p.waitForTimeout(3000); await shot('r0-start')
  console.log('ask?', await until('.mv-scene-ask', 90000))
  await shot('r1-catch')
  await click('Talk me through it'); await p.waitForTimeout(2500); await shot('r1-ask')
  const tiles = (t) => p.locator('.ans-tile', { hasText: t }).first().evaluate((e) => e.click())
  const hold = async (n, ms = 1200) => { await p.waitForTimeout(ms); await shot(n) }
  await tiles('0'); await hold('r2-wrong', 3500)
  console.log('real ask?', await until('.mv-help', 120000)); await p.waitForTimeout(1500); await shot('r3-ask')
  await click('A nudge'); await hold('r4-nudge')
  await click('One step'); await hold('r5-step')
  await click('Walk me through'); await p.waitForTimeout(150); await shot('r6-walk-mid'); await hold('r6-walk0', 1500)
  for (let i = 1; i < 8; i++) { if (!(await click('Next step'))) break; await hold('r7-walk' + i, 1500) }
  await click('Try it now'); await hold('r8-back', 1500)
  await tiles('24'); await hold('r9-right', 4000)
  await p.waitForTimeout(6000); await shot('r10-later')
  // just show me, on a second pass
  await open('board/recursion'); await until('.mv-scene-ask', 90000)
  await click('Talk me through it'); await until('.ans-tile'); await p.waitForTimeout(1500)
  await tiles('0'); await until('.mv-help', 120000); await p.waitForTimeout(1500)
  await click('Just show me'); await hold('s1-show', 2500); await p.waitForTimeout(8000); await shot('s2-show-later')
  }
  if (!ONLY || ONLY === 'dns') {
    await open('board/dns_lookup', '?mock'); await p.waitForTimeout(2500)
    for (let i = 0; i < 16; i++) { await shot('d' + String(i).padStart(2, '0')); await click('Talk me through it'); await click('Next step'); await click('Try it now'); if (await p.locator('.ans-tile').first().isVisible().catch(() => false)) await p.locator('.ans-tile').nth(i % 2).evaluate((e) => e.click()); await p.waitForTimeout(3000) }
  }
  await p.close()
}
await b.close()
console.log('violations', bad)
