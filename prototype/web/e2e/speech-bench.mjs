// Speech benchmark in a real browser, through Admin > Speech lab (§5.19, §5.20): every speech-to-text model and voice
// the image carries, and the server voices (the tts container), timed on this device. Prints a table; audio stays in the browser and no transcript is sent anywhere.
//
//   node e2e/speech-bench.mjs [http://localhost:3000] [runs=3]
//   E2E_ARGS="--disable-gpu --disable-features=WebGPU,Vulkan" times the CPU-only path (what judges' machines get)
//   E2E_DEVICE=webgpu picks "GPU (WebGPU)" where a model can use it (add E2E_ARGS=--enable-unsafe-webgpu headless)
//   E2E_PROFILE=<dir> keeps the browser's model cache between runs; E2E_ONLY=parakeet,kokoro_fp32 limits the models
import { chromium } from "playwright"
import { fileURLToPath } from "node:url"
import path from "node:path"

const BASE = process.argv[2] || "http://localhost:3000"
const RUNS = Number(process.argv[3] || 3)
const HERE = path.dirname(fileURLToPath(import.meta.url))
const CLIPS = [path.join(HERE, "ask.wav"), path.join(HERE, "explain.wav")] // 3 s; 26 s (6 s of speech, then silence)
const DEVICE = process.env.E2E_DEVICE || "wasm" // wasm | webgpu: which "Runs on" choice to pick where the model allows it
const ONLY = process.env.E2E_ONLY ? process.env.E2E_ONLY.split(",") : null

const opts = { channel: process.env.E2E_CHANNEL || "chrome",
               args: ["--autoplay-policy=no-user-gesture-required", ...(process.env.E2E_ARGS?.split(" ") ?? [])] }
const ctx = process.env.E2E_PROFILE
  ? await chromium.launchPersistentContext(process.env.E2E_PROFILE, opts)
  : await (await chromium.launch(opts)).newContext()
const page = ctx.pages?.()[0] ?? (await ctx.newPage())
const outside = new Set()
page.on("request", (r) => { const u = new URL(r.url()); if (!["localhost", "127.0.0.1"].includes(u.hostname) && u.protocol.startsWith("http")) outside.add(u.host) })
await page.goto(`${BASE}/admin/speech`, { waitUntil: "networkidle" })
await page.locator("#lab-stt option").first().waitFor({ state: "attached", timeout: 30000 })

const options = async (sel) => page.locator(`${sel} option`).evaluateAll((os) =>
  os.map((o) => ({ value: o.value, label: o.textContent, ok: !o.disabled })))
const count = () => page.locator("table tbody tr").count()
// a new row in Runs, or the error the page shows (a toast, or "Couldn't load")
async function nextRow(before) {
  await page.waitForFunction((n) => document.querySelectorAll("table tbody tr").length > n ||
    !!document.querySelector("[data-sonner-toast][data-type=error], [role=alert]"), before, { timeout: 600000 })
  const err = await page.locator("[data-sonner-toast][data-type=error], [role=alert]").first().innerText().catch(() => null)
  if ((await count()) <= before) throw new Error(`the lab showed an error: ${err}`)
}
page.on("console", (m) => m.type() === "error" && console.log("console:", m.text().slice(0, 300)))
ctx.on("requestfailed", (r) => console.log("failed:", r.url().slice(0, 160), r.failure()?.errorText))
ctx.on("response", (r) => r.status() >= 400 && console.log("http", r.status(), r.url().slice(0, 160)))
const lastRun = () => page.locator("table tbody tr").first().locator("td").allInnerTexts()

async function pickDevice(name) {
  const r = page.locator(`input[name="${name}"][value="${DEVICE}"]`)
  if ((await r.count()) && (await r.isEnabled())) await r.check() // a server voice has no device to pick
}

const rows = []
for (const o of await options("#lab-stt")) {
  if (!o.ok || (ONLY && !ONLY.includes(o.value))) continue
  await page.selectOption("#lab-stt", o.value)
  await pickDevice("lab-stt-dev")
  for (const clip of CLIPS) {
    for (let i = 0; i < RUNS; i++) {
      const before = await count()
      await page.locator('input[type="file"]').setInputFiles(clip)
      await nextRow(before)
      const [, , model, audio, load, , took, rt, text] = await lastRun()
      rows.push({ kind: "STT", model, clip: path.basename(clip), audio, load, took, rt, text: text.slice(0, 60) })
      console.log(rows.at(-1))
    }
  }
}
for (const o of await options("#lab-tts")) {
  if (!o.ok || (ONLY && !ONLY.includes(o.value))) continue
  await page.selectOption("#lab-tts", o.value)
  await pickDevice("lab-tts-dev")
  for (const n of [1, 2, 3]) {
    await page.getByRole("button", { name: `Sample ${n}` }).click()
    for (let i = 0; i < RUNS; i++) {
      const before = await count()
      await page.getByRole("button", { name: "Speak" }).click()
      await nextRow(before)
      await page.waitForFunction(() => !document.body.innerText.includes("Making the audio…"))
      const [, , model, audio, load, first, took, rt] = await lastRun()
      rows.push({ kind: "TTS", model, clip: `sample ${n}`, audio, load, first, took, rt })
      console.log(rows.at(-1))
    }
  }
}
await ctx.close()
console.table(rows)
console.log(`requests to other hosts: ${outside.size ? [...outside].join(", ") : "none"}`)
process.exit(outside.size ? 1 : 0)
