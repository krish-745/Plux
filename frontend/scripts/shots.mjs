#!/usr/bin/env node
/**
 * Screenshots of every student screen on /mvp, for design review by eye.
 *
 *   node scripts/shots.mjs [baseUrl] [outDir]
 *   node scripts/shots.mjs http://localhost:5190 .shots/$(git rev-parse --short HEAD)
 *   ONLY=today,lesson-start node scripts/shots.mjs
 *
 * No dependencies: it drives the system Chrome over the DevTools protocol with Node's built-in WebSocket (Node 22+).
 * Nothing is fetched from the network; the app under test must already be running. Each screen is captured at
 * 1440x900 and 390x844 as <screen>-<size>.png. A screen whose control isn't there (an older build) is still captured,
 * and the miss is listed at the end.
 */
import { spawn } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

const BASE = (process.argv[2] ?? 'http://localhost:5190').replace(/\/$/, '')
const OUT = resolve(process.argv[3] ?? '.shots/latest')
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const PORT = 9300 + Math.floor(Math.random() * 500)
const SIZES = [
  { name: '1440x900', width: 1440, height: 900, mobile: false },
  { name: '390x844', width: 390, height: 844, mobile: true }
]
/** ONLY=today,lesson-start limits the run to those screens. */
const ONLY = process.env.ONLY?.split(',')
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

/* ── a minimal DevTools client ─────────────────────────────── */
async function connect() {
  const profile = mkdtempSync(join(tmpdir(), 'funda-shots-'))
  const proc = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--hide-scrollbars', '--no-first-run', '--no-default-browser-check', '--mute-audio', 'about:blank'], { stdio: 'ignore' })
  let target
  for (let i = 0; i < 50 && !target; i++) {
    await sleep(200)
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()
      target = list.find((t) => t.type === 'page')
    } catch {
      /* not up yet */
    }
  }
  if (!target) throw new Error('Chrome did not start; set CHROME to its path')
  const ws = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((r, j) => ((ws.onopen = r), (ws.onerror = j)))
  let n = 0
  const pending = new Map()
  const waiters = []
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data)
    if (msg.id && pending.has(msg.id)) {
      const { ok, no } = pending.get(msg.id)
      pending.delete(msg.id)
      msg.error ? no(new Error(msg.error.message)) : ok(msg.result)
    } else if (msg.method) for (const w of [...waiters]) if (w.method === msg.method) (waiters.splice(waiters.indexOf(w), 1), w.ok(msg.params))
  }
  const send = (method, params = {}) => new Promise((ok, no) => (pending.set(++n, { ok, no }), ws.send(JSON.stringify({ id: n, method, params }))))
  const once = (method, ms = 15000) => new Promise((ok) => (waiters.push({ method, ok }), setTimeout(ok, ms)))
  await send('Page.enable')
  await send('Runtime.enable')
  return {
    send,
    once,
    async close() {
      ws.close()
      // Chrome writes its profile until it exits, so wait for that before removing it.
      await new Promise((r) => (proc.once('exit', r), proc.kill()))
      rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 })
    }
  }
}

/* ── the screens ───────────────────────────────────────────── */
const clickText = (t) => `(() => { const el = [...document.querySelectorAll('button, a, [role=tab], [role=radio], [role=button]')].find((e) => (e.getAttribute('aria-label') ?? e.textContent).trim().startsWith(${JSON.stringify(t)})); if (!el) return false; el.dispatchEvent(new MouseEvent('click', { bubbles: true })); return true })()`
const clickSel = (s) => `(() => { const el = document.querySelector(${JSON.stringify(s)}); if (!el) return false; el.click(); return true })()`
/** CardStack opens a card on pointerdown, not on click */
const press = (s) => `(() => { const el = document.querySelector(${JSON.stringify(s)}); if (!el) return false; el.dispatchEvent(new PointerEvent('pointerover', { bubbles: true })); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); return true })()`
/** Wait until text appears (or give up), so slow lessons are caught at the right moment. */
/** Scroll whatever scrolls to its end, to check content ends above the tab bar. */
const toEnd = `(() => { for (const e of [document.scrollingElement, ...document.querySelectorAll('*')]) if (e && e.scrollHeight > e.clientHeight + 4) e.scrollTop = 1e6; return true })()`
const waitText = (t, ms) => `(async () => { const end = Date.now() + ${ms}; while (Date.now() < end) { if (document.body.innerText.includes(${JSON.stringify(t)})) return true; await new Promise((r) => setTimeout(r, 250)) } return false })()`

const SCREENS = [
  { id: 'landing', hash: 'landing' },
  { id: 'today', hash: 'today' },
  { id: 'today-changes', hash: 'today/changes' },
  { id: 'today-coming', hash: 'today/coming' },
  { id: 'today-cards', hash: 'today/cards' },
  { id: 'today-cards-end', hash: 'today/cards', steps: [toEnd] },
  { id: 'today-changes-end', hash: 'today/changes', steps: [toEnd] },
  { id: 'dock-open', hash: 'today', steps: [clickSel('button.mascot')], settle: 1200 },
  { id: 'plan-today', hash: 'map', steps: [clickSel('.mv-plan-nav [role=tab]')] },
  { id: 'plan-week', hash: 'map', steps: [clickText('This week')] },
  { id: 'plan-journey', hash: 'map', steps: [clickText('Journey')] },
  { id: 'plan-degree', hash: 'map', steps: [clickText('Degree')] },
  { id: 'plan-skills', hash: 'map', steps: [clickText('Degree'), clickText('Open the Data Structures skills')] },
  { id: 'plan-history', hash: 'map', steps: [clickText('History')] },
  { id: 'cards-small', hash: 'map', steps: [clickText('Journey')] },
  { id: 'card-open', hash: 'today/cards', steps: [clickSel('.stk-box .stk-card, .stk-box > *')] , settle: 1200 },
  // The holo card (src/mvp/holo): the dev page, and a card opened from Plan's Journey grid and from Home's pile.
  { id: 'holo-dev', hash: 'dev/holo' },
  { id: 'holo-open-plan', hash: 'map', steps: [clickText('Journey'), clickSel('.jt-cards .sc-slot')], settle: 2200 },
  { id: 'holo-open-home', hash: 'today/cards', steps: [press('.stk-card')], settle: 2200 },
  { id: 'lesson-list', hash: 'board' },
  // The hand-made Board on / (root: true), for comparison: its new-board screen and its tree lesson at the question.
  { id: 'board-original', hash: 'board', root: true },
  { id: 'board-lesson', hash: 'board', root: true, pre: [clickText('Binary search trees'), clickText('Don’t ask before lessons')], wait: ['where does 7 go', 40000], settle: 1500 },
  { id: 'lesson-first-run', hash: 'board/bst', firstRun: true, settle: 2500 },
  { id: 'lesson-start', hash: 'board/bst', settle: 7000 },
  { id: 'lesson-drawing', hash: 'board/bst', settle: 4200 },
  { id: 'lesson-funnel', hash: 'board/metrics', wait: ['Tap the step', 40000] },
  { id: 'lesson-table', hash: 'board/priority', wait: ['Tap the idea', 40000] },
  { id: 'lesson-numbers', hash: 'board/recursion', wait: ['What does factorial(4) return?', 40000], settle: 1500 },
  { id: 'lesson-question', hash: 'board/bst', wait: ['Stuck?', 35000], settle: 2500 },
  { id: 'lesson-stuck', hash: 'board/bst', wait: ['Stuck?', 35000], steps: [clickText('Stuck?')], settle: 1500 },
  { id: 'lesson-answered', hash: 'board/bst', wait: ['Stuck?', 35000], steps: [clickText('Right of 6')], settle: 3500 },
  { id: 'you-know', hash: 'you' },
  { id: 'you-proof', hash: 'you', steps: [clickText('Your proof')] },
  { id: 'you-noticed', hash: 'you', steps: [clickText('What I’ve noticed')] },
  { id: 'you-sound', hash: 'you', steps: [clickText('How I sound')] },
  // Dev only: every card's chalk art in each state, captured as one tall page.
  { id: 'dev-cards', hash: 'dev/cards', query: 'dev', full: true }
]
/** SCALE=2 captures at twice the pixels, for the detail pass (joints, line ends, borders). */
const SCALE = Number(process.env.SCALE ?? 1)

async function main() {
  mkdirSync(OUT, { recursive: true })
  const c = await connect()
  const misses = []
  const js = async (expression) => (await c.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.value
  try {
    for (const size of SIZES) {
      await c.send('Emulation.setDeviceMetricsOverride', { width: size.width, height: size.height, deviceScaleFactor: SCALE, mobile: size.mobile })
      for (const s of SCREENS.filter((x) => !ONLY || ONLY.includes(x.id))) {
        // A fresh, seeded app for every screen: saved state and the Board's first-run flag are cleared or set.
        await c.send('Page.navigate', { url: `${BASE}/mvp#landing` })
        await c.once('Page.loadEventFired')
        await js(`localStorage.clear(); sessionStorage.${s.firstRun ? 'removeItem' : 'setItem'}('funda-board-intro'${s.firstRun ? '' : ", '1'"}); true`)
        const loaded = c.once('Page.loadEventFired')
        await c.send('Page.navigate', { url: `${BASE}/${s.root ? '' : 'mvp'}?shot=${s.id}${s.query ? `&${s.query}` : ''}#${s.hash}` })
        await loaded
        await sleep(2500)
        for (const step of s.pre ?? []) {
          if (!(await js(step))) misses.push(`${s.id}@${size.name}: a control was missing`)
          await sleep(4000)
        }
        if (s.wait && !(await js(waitText(s.wait[0], s.wait[1])))) misses.push(`${s.id}@${size.name}: never showed "${s.wait[0]}"`)
        for (const step of s.steps ?? []) {
          if (!(await js(step))) misses.push(`${s.id}@${size.name}: a control was missing`)
          await sleep(900)
        }
        await sleep(s.settle ?? 800)
        let clip
        if (s.full) {
          // Fixed dev tools would land mid-page in a full capture.
          await js(`document.querySelectorAll('.proto, .dialkit-root, [class*=dialkit]').forEach((e) => (e.style.display = 'none')); true`)
          const { cssContentSize: box } = await c.send('Page.getLayoutMetrics')
          clip = { x: 0, y: 0, width: size.width, height: Math.ceil(box.height), scale: 1 }
        }
        const { data } = await c.send('Page.captureScreenshot', { format: 'png', ...(clip ? { clip, captureBeyondViewport: true } : {}) })
        writeFileSync(join(OUT, `${s.id}-${size.name}.png`), Buffer.from(data, 'base64'))
        process.stdout.write('.')
      }
    }
  } finally {
    await c.close()
  }
  console.log(`\n${SCREENS.length * SIZES.length} shots in ${OUT}`)
  if (misses.length) console.log(`Missing on this build:\n  ${misses.join('\n  ')}`)
}
main().catch((e) => {
  console.error(e.message)
  process.exit(1)
})
