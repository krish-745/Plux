// Hands-free with a thinking pause (2026-11-30). pause.wav (macOS `say`, after 4 s of silence while the detector loads) says "I want to learn graphs and", then 1.3 s of
// silence, then "trees for my exam next week." Before the fix the first half was sent on its own. Two runs:
//   send   the whole sentence goes as ONE spoken turn, after the "Sending soon" ring
//   hold   a tap on the text while it waits stops the auto-send: nothing goes until Send
// Hands-free shows the wait in its strip since 2026-11-30 (data-mic-status hf-sending / hf-held).
// Needs the stack up (speech on). Uses Chrome's fake mic, playing the file once.
//
//   node e2e/pause.mjs [http://localhost:3000] [S024]
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "pause.wav")

async function run(label, during) {
  const browser = await chromium.launch({
    channel: process.env.E2E_CHANNEL || "chrome",
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
           `--use-file-for-fake-audio-capture=${WAV}%noloop`, "--autoplay-policy=no-user-gesture-required"],
  })
  const ctx = await browser.newContext({ permissions: ["microphone"] })
  const page = await ctx.newPage()
  const turns = []
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/professor/turn")) {
      try {
        const b = JSON.parse(r.postData() || "{}")
        if (b.modality === "speech") turns.push(b.text)
      } catch {}
    }
  })
  await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold", voice_patience: "normal" } })
  await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
  await page.getByRole("button", { name: /Ask the Professor/ }).click()
  await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 })
  const hf = page.getByLabel("Hands-free")
  await hf.click() // opens the mic: the file starts playing now; the box ticks once the detector has loaded
  for (let i = 0; i < 300 && !(await hf.isChecked()); i++) await page.waitForTimeout(100)
  let sawRing = false
  const t0 = Date.now()
  while (Date.now() - t0 < 45000) {
    if (await page.locator('[data-draft="sending"], [data-mic-status="hf-sending"]').isVisible().catch(() => false)) {
      sawRing = true
      if (during) {
        await during(page)
        break
      }
    }
    if (turns.length) break
    await page.waitForTimeout(100)
  }
  if (during) await page.waitForTimeout(6000) // long enough that an auto-send would have happened
  else await page.waitForTimeout(3000) // a second, stray turn would show by now
  const box = await page.locator("#dock-input").inputValue()
  const held = await page.locator('[data-draft="held"], [data-mic-status="hf-held"]').isVisible().catch(() => false)
  await browser.close()
  return { label, turns, sawRing, box, held }
}

let ok = true
const a = await run("send", null)
const one = a.turns.length === 1 && /graphs/i.test(a.turns[0]) && /trees/i.test(a.turns[0])
console.log(`${one && a.sawRing ? "PASS" : "FAIL"}  one turn with both halves, after the ring: ${JSON.stringify(a.turns)} ring=${a.sawRing}`)
ok &&= one && a.sawRing

const b = await run("hold", (page) => page.locator("#dock-input").click())
const stopped = b.turns.length === 0 && b.held && b.box.length > 0
console.log(`${stopped ? "PASS" : "FAIL"}  tapping the text stops the auto-send: turns=${JSON.stringify(b.turns)} held=${b.held} box=${JSON.stringify(b.box)}`)
ok &&= stopped

await fetch(`${BASE}/api/students/${SID}/speech`, { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ voice_mode: "hold" }) }).catch(() => {})
process.exit(ok ? 0 : 1)
