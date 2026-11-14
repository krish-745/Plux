import { spawn } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const PORT = 9300 + Math.floor(Math.random() * 500)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const BASE = process.argv[2], OUT = resolve(process.argv[3])
mkdirSync(OUT, { recursive: true })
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

const c = await connect()
const ev = async (e) => (await c.send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true })).result.value
const shot = async (name) => { const r = await c.send('Page.captureScreenshot', { format: 'png' }); writeFileSync(join(OUT, name), Buffer.from(r.data, 'base64')); console.log(name) }
await c.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 2, mobile: false })
await c.send('Page.navigate', { url: BASE }); await c.once('Page.loadEventFired'); await sleep(3000)
const t0 = Date.now()
await ev(`window.__done = 0; document.querySelector('.hc-dev-pack').click(); true`)
const freeze = (v) => ev(`window.__holoClock && (window.__holoClock.scale = ${v}); true`)
let tearShot = false, bitsShot = false, settledAt = 0
for (let i = 0; i < 400; i++) {
  const s = await ev(`(() => { const f=document.querySelector('.pk-flap'); const bits=document.querySelectorAll('.pk-bit').length; const turn=document.querySelector('.hc-layer .hc-turn'); const m=turn&&/rotateY\\(([-\\d.]+)deg/.exec(turn.style.transform); return { on: !!(f && f.classList.contains('on')), torn: !!document.querySelector('.pk-layer[data-torn]'), bits, ang: m ? +m[1] : -1 } })()`)
  if (!tearShot && s.on && !s.torn) { await sleep(120); await freeze(0); await sleep(200); await shot('h5-tear-mid@2x.png'); await freeze(1); tearShot = true; continue }
  if (!bitsShot && s.bits > 12) { await freeze(0); await sleep(200); await shot('h5-confetti@2x.png'); await freeze(1); bitsShot = true; continue }
  if (s.ang >= 179.9 && !settledAt) { settledAt = Date.now() - t0; break }
  await sleep(15)
}
console.log('turned over at ms (incl. freezes ~800):', settledAt)
await sleep(800)
await shot('h5-settled@2x.png')
console.log('bits left', await ev(`document.querySelectorAll('.pk-bit').length`))
await c.close()
