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
await c.send('Page.navigate', { url: BASE }); await c.once('Page.loadEventFired'); await sleep(2500)
await ev(`(() => { const b=[...document.querySelectorAll('.sc-slot')].find(e=>e.textContent.includes('Arrays')); b.scrollIntoView({block:'center'}); window.__holoClock && (window.__holoClock.scale = 1); b.click(); return !!b })()`)
let got = false
for (let i = 0; i < 300 && !got; i++) {
  const a = await ev(`(() => { const t=document.querySelector('.hc-layer .hc-turn'); const m=t && /rotateY\\(([-\\d.]+)deg\\)/.exec(t.style.transform); const a=m?+m[1]:0; if (a>55 && a<125 && window.__holoClock) window.__holoClock.scale = 0; return a })()`)
  if (a > 55 && a < 125) { got = a; break }
  if (a > 0 && a <= 55) await ev(`window.__holoClock && (window.__holoClock.scale = 0.05)`)
  await sleep(10)
}
console.log('mid angle', got)
await sleep(300)
await shot('h3-flip-mid@2x.png')
await ev(`window.__holoClock && (window.__holoClock.scale = 1)`)
await sleep(1500)
await shot('h3-back-open@2x.png')
console.log(await ev(`(() => { const a=document.activeElement; return a.tagName + '.' + a.className + ' | ' + (a.textContent||'').slice(0,40) })()`))
await c.close()
