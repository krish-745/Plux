// T6 (Part 5 v3 §5.10): barge-in. Hands-free on; Chrome's fake mic loops e2e/ask.wav, so the question is asked, the
// Professor starts answering aloud, and the next loop of the question arrives while it is still talking. Pass: playback
// stops (the open voice fetch is aborted), the server is told how far the reply got (spoken-upto), and the next turn
// says it overlapped playback. Run: node e2e/barge-in.mjs [http://localhost:3000] [S024]
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "ask.wav")

const browser = await chromium.launch({
  channel: process.env.E2E_CHANNEL || "chrome",
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
         "--autoplay-policy=no-user-gesture-required"],
})
const page = await (await browser.newContext({ permissions: ["microphone"] })).newPage()
page.on("console", (m) => m.type() === "error" && console.log("page error:", m.text().slice(0, 200)))
const events = []
const t0 = Date.now()
page.on("request", (r) => {
  const u = r.url()
  if (u.includes("/speech/tts?ref=")) events.push({ t: Date.now() - t0, kind: "voice" })
  if (u.includes("/speech/spoken-upto")) events.push({ t: Date.now() - t0, kind: "spoken_upto", body: r.postData() })
  if (u.includes("/professor/turn/stream")) events.push({ t: Date.now() - t0, kind: "turn", body: r.postData() })
})
page.on("requestfailed", (r) => r.url().includes("/speech/tts?ref=") && events.push({ t: Date.now() - t0, kind: "voice_aborted" }))
await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
await page.getByRole("button", { name: /Ask the Professor/ }).click()
await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 })
const hf = page.getByLabel("Hands-free")
await hf.click()  // the box shows checked once the voice-activity detector has started
for (let i = 0; i < 60 && !(await hf.isChecked()); i++) await page.waitForTimeout(1000)
console.log("hands-free on:", await hf.isChecked())
await page.waitForTimeout(40000)
await browser.close()
const turns = events.filter((e) => e.kind === "turn")
const upto = events.filter((e) => e.kind === "spoken_upto")
const overlapped = turns.some((e) => (e.body || "").includes('"overlapped_playback":true'))
console.log(`turns ${turns.length}, voice lines ${events.filter((e) => e.kind === "voice").length}, aborted ` +
  `${events.filter((e) => e.kind === "voice_aborted").length}, spoken-upto ${upto.length}, overlapped turn ${overlapped}`)
process.exit(upto.length > 0 && overlapped ? 0 : 1)
