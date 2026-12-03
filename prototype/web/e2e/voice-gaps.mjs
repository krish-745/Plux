// Spoken replies, line by line (2026-11-30): a long spoken answer must flow without a stall between lines. Asks
// "Explain in five or six sentences how recursion works, step by step, with the call stack." (explain.wav, macOS say), then reads the
// player's own timings (the funda.debug.voice flag, lib/speech/player.ts mark) and prints, per line: when it was
// queued, how long its audio took to make, how long it plays, and the silence before it.
//
//   node e2e/voice-gaps.mjs [http://localhost:3000] [S024]       E2E_DUMP=1 also prints every raw mark
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "explain.wav")
const MAX_GAP_MS = Number(process.env.MAX_GAP_MS || 300)

const browser = await chromium.launch({
  channel: process.env.E2E_CHANNEL || "chrome",
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
         "--autoplay-policy=no-user-gesture-required"],
})
const ctx = await browser.newContext({ permissions: ["microphone"] })
await ctx.addInitScript(() => localStorage.setItem("funda.debug.voice", "1"))
const page = await ctx.newPage()
await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
await page.getByRole("button", { name: /Ask the Professor/ }).click()
const mic = page.getByRole("button", { name: /to talk/ })
await mic.waitFor({ timeout: 30000 })
await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 })
const box = await mic.boundingBox()
await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
await page.mouse.down()
await page.waitForTimeout(7000) // the question is about 5 s long
await page.mouse.up()

// wait until the voice has been quiet for 8 s after it started
let last = 0, quietSince = Date.now()
for (let i = 0; i < 240; i++) {
  await page.waitForTimeout(1000)
  const n = await page.evaluate(() => (window.__fundaVoiceLog ?? []).length)
  if (n !== last) { last = n; quietSince = Date.now() }
  else if (n > 0 && Date.now() - quietSince > 8000 && !(await page.getByRole("button", { name: "Stop talking" }).isVisible().catch(() => false))) break
}
const log = await page.evaluate(() => window.__fundaVoiceLog ?? [])
const asked = await page.locator("#dock-input").inputValue().catch(() => "")
await browser.close()
if (process.env.E2E_DUMP) for (const e of log) console.log(JSON.stringify(e)) // every mark, for a gap this table can't explain

const lines = new Map()
for (const e of log) {
  const l = lines.get(e.ref) ?? { ref: e.ref }
  if (e.what === "start" || e.what === "end") l[e.what] ??= e.t_audio
  else l[e.what] ??= e.t
  if (e.chars) l.chars = e.chars
  if (e.audio_ms) l.audio_ms = e.audio_ms
  if (e.what === "end") l.end = e.t_audio
  lines.set(e.ref, l)
}
const rows = [...lines.values()].filter((l) => l.start !== undefined).sort((a, b) => a.start - b.start)
if (!rows.length) {
  console.log("FAIL  no spoken lines were recorded", JSON.stringify(log).slice(0, 300), asked)
  process.exit(1)
}
const t0 = Math.min(...rows.map((r) => r.queued ?? r.start))
let maxGap = 0, made = 0, audio = 0, modelWait = null
console.log("line  queued  ready(ms after queued)  audio(ms)  chars  silence-before(ms)")
rows.forEach((r, i) => {
  const gap = i ? r.start - rows[i - 1].end : r.start - (r.queued ?? r.start)
  // after the reflex line (R-101) the wait is the model writing its reply, not the voice: reported, not barred
  const afterReflex = i && rows[i - 1].ref.startsWith("tpl:reflex.")
  if (afterReflex) modelWait = Math.round(r.start - rows[i - 1].end)
  else if (i) maxGap = Math.max(maxGap, gap)
  const m = r.made && r.queued !== undefined ? r.made - r.queued : 0
  audio += r.audio_ms ?? 0
  console.log(`${String(i + 1).padStart(4)}  ${String((r.queued ?? 0) - t0).padStart(6)}  ${String(m).padStart(21)}  ${String(r.audio_ms ?? "").padStart(9)}  ${String(r.chars ?? "").padStart(5)}  ${String(Math.round(gap)).padStart(8)}${i ? "" : "  (first sound)"}`)
})
// throughput: from the first text arriving to the last line's audio being ready, against the audio made
const firstText = Math.min(...rows.map((r) => r.text ?? Infinity)), lastMade = Math.max(...rows.map((r) => r.made ?? 0))
made = lastMade - firstText
const rtf = audio ? made / audio : 0
console.log(`real-time factor (time to make all of it ÷ time to play it; includes loading the voice): ${rtf.toFixed(2)}`)
// every piece's sound in order (a line can be several pieces): the silences inside lines count too
const plays = log.filter((e) => e.what === "start" || e.what === "end")
const spans = []
for (let i = 0; i + 1 < plays.length; i += 2) spans.push([plays[i].t_audio, plays[i + 1].t_audio, plays[i].ref])
spans.sort((a, b) => a[0] - b[0])
let pieceGap = 0
for (let i = 1; i < spans.length; i++)
  if (!(spans[i - 1][2].startsWith("tpl:reflex.") && spans[i][2] !== spans[i - 1][2])) // the model's wait, as above
    pieceGap = Math.max(pieceGap, spans[i][0] - spans[i - 1][1])
console.log(`${spans.length} pieces; the longest silence between any two pieces is ${Math.round(pieceGap)} ms`)
if (modelWait != null) console.log(`after the reflex line, ${modelWait} ms until the reply's first sound (the model writing; not barred here)`)
maxGap = Math.max(maxGap, pieceGap)
// On a device that makes the voice faster than it plays (rtf <= 1), nothing should be heard as a gap. Slower than
// that, some silence between sentences can't be avoided; what must never come back is the multi-second stall of
// the old one-line-ahead player (4.7 s measured before the fix).
const bar = rtf <= 1 ? MAX_GAP_MS : Number(process.env.STALL_MS || 2000)
const ok = rows.length >= 2 && maxGap <= bar
console.log(`${ok ? "PASS" : "FAIL"}  ${rows.length} lines; the longest silence is ${Math.round(maxGap)} ms (bar ${bar} ms` +
  `${rtf > 1 ? ": this device makes the voice slower than real time, so the bar is the old stall" : ""})`)
process.exit(ok ? 0 : 1)
