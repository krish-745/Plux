// V8 (Part 5 v4 §5.9): when the voice fails, the answers are captions, nothing sticks in "speaking", and the mic still
// works. Two cases, each in a fresh context:
//   load  the Kokoro model files 404, so the TTS worker throws on load
//   line  one line's text can't be fetched (/speech/say 500), so that one line fails and the queue moves on
// (Indus configured but down is V1's job: the config then reports Kokoro, with fallback_from "indus".)
// Needs the stack with SPEECH_TTS=kokoro (the default). Uses the same fake mic as speech-egress.mjs.
//
//   node e2e/speech-fallback.mjs [http://localhost:3000] [S024]
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "ask.wav")

async function ask(page) {
  const mic = page.getByRole("button", { name: /to talk/ })
  await mic.waitFor({ timeout: 30000 })
  await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 })
  const box = await mic.boundingBox()
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.waitForTimeout(4500)
  await page.mouse.up()
  let transcript = ""
  for (let i = 0; i < 120 && !transcript; i++) {
    await page.waitForTimeout(1000)
    transcript = await page.locator("#dock-input").inputValue()
  }
  return transcript
}

async function run(label, route) {
  const browser = await chromium.launch({
    channel: process.env.E2E_CHANNEL || "chrome",
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
           "--autoplay-policy=no-user-gesture-required"],
  })
  const ctx = await browser.newContext({ permissions: ["microphone"] })
  await route(ctx)
  const page = await ctx.newPage()
  await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
  await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
  await page.getByRole("button", { name: /Ask the Professor/ }).click()
  const first = await ask(page)
  await page.waitForTimeout(20000) // the reply arrives, the voice tries and fails
  const stuck = await page.getByRole("button", { name: "Stop talking" }).isVisible().catch(() => false)
  const second = await ask(page) // the mic still works after the failure
  await browser.close()
  const ok = !!first && !!second && !stuck
  console.log(`${label}: first ${JSON.stringify(first)}, second ${JSON.stringify(second)}, stuck speaking: ${stuck} -> ` +
    (ok ? "PASS" : "FAIL"))
  return ok
}

const a = await run("kokoro fails on load", (ctx) =>
  ctx.route("**/speech/models/onnx-community/Kokoro-82M-v1.0-ONNX/**", (r) => r.fulfill({ status: 404, body: "" })))
let n = 0
const b = await run("one line fails", (ctx) =>
  ctx.route("**/speech/say?ref=*", (r) => (n++ === 0 ? r.fulfill({ status: 500, body: "" }) : r.continue())))
process.exit(a && b ? 0 : 1)
