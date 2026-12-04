// T13 (Part 5 v3 §5.10) and V3 (v4 §5.9): browser egress with the real speech models (Whisper Hinglish in, Kokoro out by
// default; Indus lines come as /speech/tts, Kokoro lines as /speech/say plus the voice model and voice file). Chromium hears e2e/ask.wav ("What should I do
// next?", made by our own voice service) as its microphone. The script turns speech on, holds the mic, lets the reply
// play in the Professor's voice, and records every request the page makes. Pass: every request went to the app's own
// origin. Run twice, the second time in a fresh context with no cache, so a cached model can't hide a remote fetch.
//
//   node e2e/speech-egress.mjs [http://localhost:3000] [S024]
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "ask.wav")
const origin = new URL(BASE).origin

async function once(label) {
  const browser = await chromium.launch({
    channel: process.env.E2E_CHANNEL || "chrome", // installed Chrome, new headless mode (real media stack)
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
           "--autoplay-policy=no-user-gesture-required"],
  })
  const ctx = await browser.newContext({ permissions: ["microphone"] })
  const page = await ctx.newPage()
  const seen = []
  page.on("request", (r) => seen.push(r.url()))
  page.on("worker", (wk) => wk.on("console", () => {}))
  const t0 = Date.now()
  // speech on for this student (the API route the You card calls), then the dock
  await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
  await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
  await page.getByRole("button", { name: /Ask the Professor/ }).click()
  const mic = page.getByRole("button", { name: /to talk/ })
  await mic.waitFor({ timeout: 30000 })
  await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 }) // the model loads when the dock opens
  const box = await mic.boundingBox()
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.waitForTimeout(4500) // hold while the fake mic plays the question
  await page.mouse.up()
  let transcript = ""
  for (let i = 0; i < 120 && !transcript; i++) {
    await page.waitForTimeout(1000)
    transcript = await page.locator("#dock-input").inputValue()
  }
  // the transcript auto-sends after 1.5 s; wait for the reply and its audio requests
  await page.waitForResponse((r) => /\/speech\/(tts|say)\?ref=/.test(r.url()), { timeout: 60000 }).catch(() => null)
  await page.waitForTimeout(15000) // Kokoro loads its model on the first line, then fetches its voice file
  await browser.close()
  const foreign = [...new Set(seen.filter((u) => !u.startsWith(origin) && !u.startsWith("data:") && !u.startsWith("blob:")))]
  const tts = seen.filter((u) => /\/speech\/(tts|say)\?ref=/.test(u)).length
  const voiceFile = seen.some((u) => u.includes("/Kokoro-82M-v1.0-ONNX/voices/"))
  const models = seen.filter((u) => u.includes("/speech/models/")).length
  console.log(`${label}: transcript ${JSON.stringify(transcript)}; ${seen.length} requests, ${models} model files, ` +
    `${tts} voice lines, Kokoro voice file from our origin: ${voiceFile}, ${foreign.length} to other hosts; ${((Date.now() - t0) / 1000).toFixed(1)} s`)
  if (foreign.length) console.log("  other hosts:", foreign.slice(0, 10))
  return { ok: foreign.length === 0 && !!transcript && tts > 0, transcript }
}

const a = await once("run 1")
const b = await once("run 2 (fresh context)")
process.exit(a.ok && b.ok ? 0 : 1)
