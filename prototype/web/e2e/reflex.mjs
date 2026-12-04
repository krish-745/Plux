// The reflex lane (PRD v2 R-101): from releasing the mic to the first sound of the reflex line, over several holds.
// Bar: p50 under 1.5 s (05b R-101). Needs no LLM: the reflex plays before the transcript or the reply. Reads the
// player's own timings (the funda.debug.voice flag, lib/speech/player.ts mark).
//
//   node e2e/reflex.mjs [http://localhost:3000] [S024] [runs=5]
//   E2E_ARGS="--disable-gpu --disable-features=WebGPU" tries the CPU path (Whisper small.en)
//   E2E_PROFILE=<dir> keeps the browser's model cache between runs (the first run on a fresh profile downloads ~0.9 GB)
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const RUNS = Number(process.argv[4] || 5)
// ask.wav loops a 3 s question, so every hold catches speech. explain.wav would not do: it is 6 s of speech, then 20 s
// of silence, so later holds record silence and the guard rightly drops them ("I didn't catch that").
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), process.env.E2E_WAV || "ask.wav")
const BAR_MS = 1500

const args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
              "--autoplay-policy=no-user-gesture-required",
              ...(process.env.E2E_ARGS ? process.env.E2E_ARGS.split(" ") : [])] // e.g. "--disable-features=WebGPU"
const opts = { channel: process.env.E2E_CHANNEL || "chrome", permissions: ["microphone"], args }
const ctx = process.env.E2E_PROFILE
  ? await chromium.launchPersistentContext(process.env.E2E_PROFILE, opts)
  : await (await chromium.launch(opts)).newContext({ permissions: ["microphone"] })
await ctx.addInitScript(() => localStorage.setItem("funda.debug.voice", "1"))
const page = ctx.pages?.()[0] ?? (await ctx.newPage())
await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
await page.getByRole("button", { name: /Ask the Professor/ }).click()
const mic = page.getByRole("button", { name: /to talk/ })
await mic.waitFor({ timeout: 30000 })
await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 })

const ms = []
for (let run = 1; run <= RUNS; run++) {
  const seen = await page.evaluate(() => (window.__fundaVoiceLog ?? []).length)
  const box = await mic.boundingBox()
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.waitForTimeout(6000)
  await page.mouse.up()
  const released = await page.evaluate(() => performance.now())
  let start = null
  for (let i = 0; i < 120 && start === null; i++) {
    await page.waitForTimeout(250)
    start = await page.evaluate((from) => {
      const e = (window.__fundaVoiceLog ?? []).slice(from).find((x) => x.ref.startsWith("tpl:reflex.") && x.what === "start")
      return e ? (e.t_audio ?? e.t) : null
    }, seen)
  }
  const got = start === null ? null : Math.round(start - released)
  console.log(`run ${run}: ${got === null ? "no reflex within 30 s" : `${got} ms from release to the reflex's first sound`}`)
  if (got !== null) ms.push(got)
  await page.waitForTimeout(12000) // let the turn finish (or fail) before the next hold
}
await ctx.close()

ms.sort((a, b) => a - b)
const p50 = ms.length ? ms[Math.floor((ms.length - 1) / 2)] : null
console.log(`p50 ${p50 ?? "n/a"} ms over ${ms.length} of ${RUNS} runs (bar ${BAR_MS} ms)`)
process.exit(p50 !== null && p50 < BAR_MS && ms.length === RUNS ? 0 : 1)
