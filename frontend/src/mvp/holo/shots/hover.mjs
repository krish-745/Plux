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
const shot = async (name, clip) => { const r = await c.send('Page.captureScreenshot', { format: 'png', ...(clip ? { clip: { ...clip, scale: clip.scale ?? 1 } } : {}) }); writeFileSync(join(OUT, name), Buffer.from(r.data, 'base64')); console.log(name) }
await c.send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 2, mobile: false })
const PICK = process.env.PICK || 'Arrays', TAG = process.env.TAG || ''
await c.send('Page.navigate', { url: BASE }); await c.once('Page.loadEventFired'); await sleep(2500)
const info = await ev(`(() => { const all=[...document.querySelectorAll('.mv-cf .hd')].map(h=>h.closest('.mv-cf')).filter(e=>{const r=e.getBoundingClientRect();return r.width>60&&r.top>0&&r.bottom<innerHeight}); const card=all.find(e=>e.textContent.includes(${JSON.stringify(PICK)}))||all[0]; card.scrollIntoView({block:'center'}); const grid=card.closest('[class*=grid],[class*=tree],section')||card.parentElement.parentElement; const g=grid.getBoundingClientRect(), r=card.getBoundingClientRect(), a=card.querySelector('.hd').getBoundingClientRect(); return {n:all.length, cls:card.className, g:[g.x,g.y,g.width,g.height], r:[r.x,r.y,r.width,r.height], a:[a.x,a.y,a.width,a.height]} })()`)
console.log(JSON.stringify(info))
const [gx, gy, gw, gh] = info.g, [rx, ry, rw, rh] = info.r, [ax, ay, aw, ah] = info.a
const pad = 24
const gclip = { x: Math.max(0, gx - pad), y: Math.max(0, gy - pad), width: Math.min(1440, gw + 2 * pad), height: Math.min(900 - Math.max(0, gy - pad), gh + 2 * pad) }
await c.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: 5, y: 5 }); await sleep(400)
await shot(`h6${TAG}-grid-rest@2x.png`, gclip)
for (const [n, fx, fy] of [['left', 0.2, 0.3], ['right', 0.85, 0.7]]) {
  for (let i = 0; i <= 6; i++) { await c.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: rx + rw * (0.5 + (fx - 0.5) * i / 6), y: ry + rh * (0.5 + (fy - 0.5) * i / 6) }); await sleep(30) }
  await sleep(500)
  if (n === 'left') await shot(`h6${TAG}-grid-hover@2x.png`, gclip)
  await shot(`h6${TAG}-card-hover-${n}@2x.png`, { x: rx - 16, y: ry - 16, width: rw + 32, height: rh + 32, scale: 2 })
  if (n === 'left') await shot(`h6${TAG}-icon-edge-zoom@2x.png`, { x: ax + aw * 0.45, y: ay - aw * 0.08, width: aw * 0.6, height: ah * 0.6, scale: 4 })
}
await c.close()
