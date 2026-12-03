// The mic shows what it is doing. A tap opens it (data-state="listening", a red "Listening" strip with live bars and a
// timer); a second tap closes it, and it turns the clip into text; holding it is push-to-talk; a blocked mic says how
// to allow it. Chrome's fake mic plays e2e/ask.wav. Run: node e2e/mic.mjs [http://localhost:3000] [S024]
import path from "node:path"
import { fileURLToPath } from "node:url"
import { chromium } from "playwright"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "ask.wav")
const results = []
const check = (name, ok, note = "") => {
  results.push(ok)
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${note ? `  ${note}` : ""}`)
}

async function openDock(page) {
  await page.goto(`${BASE}/s/${SID}`, { waitUntil: "domcontentloaded" })
  await page.getByRole("button", { name: /Ask the Professor/ }).click()
  const mic = page.getByRole("button", { name: /to talk/ })
  await mic.waitFor({ timeout: 30000 })
  return mic
}
const state = (page) => page.locator("[data-state][data-ready]").getAttribute("data-state")

const browser = await chromium.launch({
  channel: process.env.E2E_CHANNEL || "chrome",
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
         "--autoplay-policy=no-user-gesture-required"],
})
const ctx = await browser.newContext({ permissions: ["microphone"], viewport: { width: 1280, height: 800 } })
const prefs0 = await (await ctx.request.get(`${BASE}/api/students/${SID}/speech`)).json()
await ctx.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
const page = await ctx.newPage()
page.on("console", (m) => m.type() === "error" && console.log("page error:", m.text().slice(0, 200)))

try {
  const mic = await openDock(page)
  await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 }) // the model loads when the dock opens
  check("idle: the mic says how to use it", (await mic.getAttribute("aria-label")) === "Tap or hold to talk")

  // 1. a tap opens it and it stays open
  await mic.click()
  const listening = await page.locator('[data-state="listening"]').waitFor({ timeout: 10000 }).then(() => true, () => false)
  check("a tap opens the mic and it stays open", listening, await state(page))
  check("a Listening strip shows, with a timer", await page.locator('[data-mic-status="listening"]').isVisible().catch(() => false))
  // the test clip has quiet gaps: watch for a few seconds
  const moving = await page.waitForFunction(() => {
    const bars = document.querySelectorAll('[data-mic-status="listening"] span[style*="scaleY"]')
    return Array.from(bars).some((b) => !b.style.transform.includes("scaleY(0.15)"))
  }, null, { timeout: 6000, polling: 50 }).then(() => true, () => false)
  check("the level bars move with the voice", moving)
  await page.waitForTimeout(1200)
  check("the timer counts", /0:0[1-9]/.test(await page.locator('[data-mic-status="listening"]').innerText()))

  // 2. a second tap closes it (or a pause already did), then it turns into text: in the box, or already sent
  const said0 = await page.getByText(/what should I do next/i).count()
  await page.getByRole("button", { name: "Stop listening" }).click({ timeout: 2000 }).catch(() => {})
  const after = await page.waitForFunction(
    () => document.querySelector("[data-state][data-ready]")?.getAttribute("data-state") !== "listening", null, { timeout: 5000 },
  ).then(() => true, () => false)
  check("a second tap closes the mic", after, await state(page))
  let transcript = ""
  for (let i = 0; i < 600 && !transcript; i++) {
    await page.waitForTimeout(200)
    transcript = await page.locator("#dock-input").inputValue()
    if (!transcript && (await page.getByText(/what should I do next/i).count()) > said0) transcript = "(sent)"
  }
  check("what was said turns into text", transcript.length > 0, JSON.stringify(transcript.slice(0, 60)))
  await page.locator("#dock-input").fill("") // don't send it
  await page.waitForTimeout(2000)

  // 3. holding is push-to-talk
  const box = await mic.boundingBox()
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.down()
  await page.waitForTimeout(1500)
  check("holding listens", (await state(page)) === "listening")
  await page.mouse.up()
  const released = await page.waitForFunction(
    () => document.querySelector("[data-state][data-ready]")?.getAttribute("data-state") !== "listening", null, { timeout: 5000 },
  ).then(() => true, () => false)
  check("letting go stops", released, await state(page))
  await page.waitForTimeout(3000)
  await page.locator("#dock-input").fill("")
} finally {
  await browser.close()
}

// 4. a blocked mic says how to allow it
const denied = await chromium.launch({ channel: process.env.E2E_CHANNEL || "chrome", args: ["--deny-permission-prompts"] })
try {
  const dctx = await denied.newContext({ viewport: { width: 1280, height: 800 } })
  const dpage = await dctx.newPage()
  const mic = await openDock(dpage)
  await dpage.locator('[data-ready="true"]').waitFor({ timeout: 300000 })
  await mic.click()
  const err = await dpage.locator('[data-state="error"]').waitFor({ timeout: 15000 }).then(() => true, () => false)
  const words = await dpage.locator('[data-mic-status="error"]').innerText().catch(() => "")
  check("a blocked mic shows the error state and how to fix it", err && /blocked|No microphone/.test(words), words.slice(0, 80))
} finally {
  await denied.close()
}

const restore = await chromium.launch({ channel: process.env.E2E_CHANNEL || "chrome" })
await (await restore.newContext()).request.post(`${BASE}/api/students/${SID}/speech`, {
  data: { speech_on: prefs0.speech_on, voice_mode: prefs0.voice_mode },
})
await restore.close()
const passed = results.filter(Boolean).length
console.log(`mic e2e: ${passed} of ${results.length} passed`)
process.exit(passed === results.length ? 0 : 1)
