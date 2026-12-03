// Hands-free shows what it's doing (2026-11-30). Chrome's fake mic plays e2e/pause.wav (4 s quiet, one sentence with
// a thinking pause, then 12 s quiet; ask.wav loops with gaps shorter than the send wait, so it never sends). Hands-free on; the strip
// (data-mic-status hf-*) must pass through listening, hearing, sending (with a countdown) and thinking or speaking,
// in that order; Pause must stop it hearing; unticking hands-free must remove the strip.
// Run: node e2e/hands-free-states.mjs [http://localhost:3000] [S024]
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S024"
const WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), "pause.wav")

const browser = await chromium.launch({
  channel: process.env.E2E_CHANNEL || "chrome",
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${WAV}`,
         "--autoplay-policy=no-user-gesture-required"],
})
const page = await (await browser.newContext({ permissions: ["microphone"] })).newPage()
page.on("console", (m) => m.type() === "error" && console.log("page error:", m.text().slice(0, 200)))
await page.request.post(`${BASE}/api/students/${SID}/speech`, { data: { speech_on: true, voice_mode: "hold" } })
await page.goto(`${BASE}/s/${SID}`, { waitUntil: "networkidle" })
await page.getByRole("button", { name: /Ask the Professor/ }).click()
await page.locator('[data-ready="true"]').waitFor({ timeout: 300000 })
// record every state the strip shows, and the countdown text, from inside the page
await page.evaluate(() => {
  window.__hf = []
  const seen = () => {
    const el = document.querySelector('[data-mic-status^="hf-"], [data-mic-status="error"]')
    const s = el ? `${el.getAttribute("data-mic-status")}|${el.textContent?.match(/Sending in \d/)?.[0] ?? ""}` : "none"
    if (window.__hf.at(-1) !== s) window.__hf.push(s)
  }
  new MutationObserver(seen).observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true })
})
const hf = page.getByLabel("Hands-free")
await hf.click()
for (let i = 0; i < 60 && !(await hf.isChecked()); i++) await page.waitForTimeout(1000)
console.log("hands-free on:", await hf.isChecked())
for (let i = 0; i < 40; i++) {  // until a reply starts, at most 40 s
  const k = await page.evaluate(() => window.__hf.map((s) => s.split("|")[0]))
  if (k.includes("hf-thinking") || k.includes("hf-speaking")) break
  await page.waitForTimeout(1000)
}
await page.getByRole("button", { name: "Pause", exact: true }).first().click().catch(() => {})
await page.waitForTimeout(1500)
const pausedShown = await page.locator('[data-mic-status="hf-paused"]').count()
await page.waitForTimeout(4000)
const heardWhilePaused = (await page.evaluate(() => window.__hf)).slice(-3).some((s) => s.startsWith("hf-hearing"))
await hf.click()
await page.waitForTimeout(1500)
const stripGone = (await page.locator('[data-mic-status^="hf-"]').count()) === 0
const states = await page.evaluate(() => window.__hf)
await browser.close()

const kinds = states.map((s) => s.split("|")[0])
const first = (k) => kinds.indexOf(k)
const order = ["hf-listening", "hf-hearing", "hf-sending"].map(first)
const afterSend = kinds.slice(order[2]).some((k) => k === "hf-thinking" || k === "hf-speaking")
const countdown = states.some((s) => /Sending in \d/.test(s))
const ok = order.every((i) => i >= 0) && order[0] < order[1] && order[1] < order[2] && afterSend && countdown
  && pausedShown > 0 && !heardWhilePaused && stripGone && !kinds.includes("error")
console.log("states:", kinds.join(" → "))
console.log({ order, afterSend, countdown, pausedShown: pausedShown > 0, heardWhilePaused, stripGone })
process.exit(ok ? 0 : 1)
