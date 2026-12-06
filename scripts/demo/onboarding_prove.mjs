// The onboarding replay with its live "Prove it", in a real browser, for each walk-through student.
// It replays the student's answers, answers the three test-out questions from docs/demo/prove-it-answers.md
// (pressing the option's letter), checks Plux says the result is on the student's record, and that the replay
// lands on that student's Today. It changes the students' records (once per course): reset afterwards.
// Usage: node scripts/demo/onboarding_prove.mjs <web base> <out dir> [N01 C011 S037]
// Needs @playwright/test from frontend/node_modules and Chrome.
import { createRequire } from 'node:module'
import { mkdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const { chromium } = createRequire(join(root, 'frontend', 'package.json'))('@playwright/test')
const [base = 'http://127.0.0.1:5210', out = '/tmp/onboarding-prove', ...only] = process.argv.slice(2)
const sids = only.length ? only : ['N01', 'C011', 'S037']

/** Each student's picks as option letters, in order, from the answer sheet. */
function letters(sid) {
  const md = readFileSync(join(root, 'docs', 'demo', 'prove-it-answers.md'), 'utf8')
  const part = md.split(/^## /m).find((s) => s.startsWith(`${sid}:`)) ?? ''
  return part.split(/^\d+\. /m).slice(1).map((q) => {
    const opts = q.split('\n').filter((l) => l.trim().startsWith('- '))
    return 'abcd'[opts.findIndex((l) => l.includes('(pick this)'))]
  })
}

mkdirSync(out, { recursive: true })
const b = await chromium.launch({ channel: 'chrome', headless: true })
let failed = 0
for (const sid of sids) {
  const picks = letters(sid)
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
  const errs = []
  p.on('response', (r) => { if (r.url().includes('/api/') && r.status() >= 400) errs.push(`${r.status()} ${r.url().split('/api/')[1]}`) })
  p.on('pageerror', (e) => errs.push(`pageerror ${String(e).slice(0, 120)}`))
  await p.goto(`${base}/riffs/onboarding/v4`, { waitUntil: 'domcontentloaded' })
  await p.waitForTimeout(5000)
  await p.getByText(`Replay ${sid}’s answers`).click()
  const seen = []
  for (let i = 0; i < picks.length; i++) {
    await p.getByText(`· ${i + 1} of 3`).first().waitFor({ timeout: 90000 })
    await p.waitForTimeout(1200)
    await p.screenshot({ path: `${out}/${sid}-q${i + 1}.png` })
    seen.push(picks[i])
    await p.keyboard.press(picks[i])
    await p.waitForTimeout(2500)
  }
  await p.waitForTimeout(4000)
  await p.screenshot({ path: `${out}/${sid}-proven.png` })
  const said = (await p.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ')
  const proven = /proven/i.test(said)
  const onRecord = /on your record now/i.test(said)
  await p.waitForURL(/\/riffs\/today\//, { timeout: 120000 }).catch(() => {})
  await p.waitForTimeout(5000)
  await p.screenshot({ path: `${out}/${sid}-today.png` })
  const ok = proven && onRecord && p.url().includes(`/riffs/today/`) && !errs.length
  if (!ok) failed++
  console.log(JSON.stringify({ sid, picks: seen.join(''), proven, onRecord, landed: p.url().replace(base, ''), errors: errs }))
  await p.context().close()
}
await b.close()
process.exit(failed ? 1 : 0)
