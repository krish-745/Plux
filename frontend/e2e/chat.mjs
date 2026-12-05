import { chromium } from '@playwright/test'
const O = '/tmp/board-p1s/chat-shots/'
const U = 'http://localhost:5196/mvp'
const b = await chromium.launch({ channel: 'chrome' })
const p = await b.newPage({ viewport: { width: 1440, height: 900 } })
const log = []
p.on('websocket', ws => { ws.on('framereceived', f => { const s = String(f.payload); if (s[0]==='{') { const j = JSON.parse(s); log.push(['RECV', j.type, (j.text||j.title||j.message||'').slice(0,80)]) } }); ws.on('framesent', f => log.push(['SENT', String(f.payload).slice(0,160)])) })
const shot = n => p.screenshot({ path: O + n + '.png' })
await p.goto(U + '#board'); await p.waitForTimeout(3000)
{ const s = p.getByText('Skip', { exact: true }); if (await s.isVisible().catch(()=>false)) await s.click() } await p.waitForTimeout(2500)
await shot('01-start-default')
console.log('ROWS', JSON.stringify(await p.locator('.row-copy b').allInnerTexts()), JSON.stringify(await p.locator('.any a').allInnerTexts()))
await p.evaluate(() => localStorage.setItem('funda-persona', 'pm')); await p.reload(); await p.waitForTimeout(4000)
{ const s = p.getByText('Skip', { exact: true }); if (await s.isVisible().catch(()=>false)) await s.click() } await p.waitForTimeout(2500)
await shot('03-start-persona-pm'); console.log('ROWS-PM', JSON.stringify(await p.locator('.row-copy b').allInnerTexts()), JSON.stringify(await p.locator('.any a').allInnerTexts()))
await p.evaluate(() => localStorage.setItem('funda-persona', 'sde'))
await p.goto(U + '#board/recursion'); await p.reload(); await p.waitForTimeout(7000); await shot('04-lesson')
const box = p.locator('textarea:visible').last()
const ask = async t => { if (!(await box.isVisible().catch(()=>false))) await p.getByRole('button', { name: 'Type' }).click(); await p.waitForTimeout(500); await box.fill(t); await box.press('Enter') }
await ask('wait, why does the stack grow downward?'); await p.waitForTimeout(14000); await shot('05-free-question')
await ask('/btw what is a heap?'); await p.waitForTimeout(14000); await shot('06-btw-panel')
console.log('POPOVER', await p.locator('.btw').count(), 'SAMPLE', await p.getByText('Sample answer').count())
for (const l of log) console.log(l.join(' '))
await b.close()
