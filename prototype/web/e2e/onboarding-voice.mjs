// Onboarding by voice (2026-11-30): a new student goes through all of /start speaking only. Transcripts are injected
// through the page's own draft path (the funda.e2e.voice flag, components/funda/onboard-voice.tsx), so this checks
// what the words do; e2e/pause.mjs and speech-egress.mjs check the microphone and the models. Also checks that the
// guide's lines are fetched for the voice (by reference) and that the speech choice carries over to the student.
//
//   node e2e/onboarding-voice.mjs [http://localhost:3000]
import { chromium } from "playwright"

const BASE = process.argv[2] || "http://localhost:3000"
const browser = await chromium.launch({ channel: process.env.E2E_CHANNEL || "chrome",
                                        args: ["--autoplay-policy=no-user-gesture-required"] })
const ctx = await browser.newContext({ viewport: { width: 1100, height: 900 } })
await ctx.addInitScript(() => {
  if (!sessionStorage.getItem("e2e-fresh")) {
    localStorage.removeItem("funda-onboarding-draft")
    localStorage.removeItem("funda.onboarding.speech")
    sessionStorage.setItem("e2e-fresh", "1")
  }
  localStorage.setItem("funda.e2e.voice", "1")
})
const page = await ctx.newPage()
const said = [] // lines the voice fetched, by ref
page.on("request", (r) => {
  const m = r.url().match(/\/say\?ref=([^&]+)/)
  if (m) said.push(decodeURIComponent(m[1]))
})
page.on("console", (m) => m.type() === "error" && console.log("page error:", m.text().slice(0, 160)))

const results = []
const check = (name, ok, note = "") => {
  results.push(ok)
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${note ? `  ${note}` : ""}`)
}
async function hear(text) {
  await page.waitForFunction(() => typeof window.__fundaHeard === "function", null, { timeout: 15000 })
  await page.evaluate((t) => window.__fundaHeard(t), text)
  await page.waitForTimeout(1300) // the draft's short wait, then the act
}
const heading = (re) => page.getByText(re).first().waitFor({ timeout: 20000 }).then(() => true, () => false)

await page.goto(`${BASE}/start`, { waitUntil: "domcontentloaded" })
await page.getByRole("button", { name: "Talk me through it" }).click({ timeout: 30000 })
await page.waitForTimeout(2500)
check("'Talk me through it' says hello and the first step's line", said.includes("tpl:onb.talk") && said.includes("tpl:guide.consent"),
  said.join(" "))

await hear("Yes, I agree")
const ticked = await page.locator('[data-voice-role="consent"][data-checked]').count()
check("'yes, I agree' ticks both consent boxes", ticked === 2, `${ticked} ticked`)
await hear("next")
check("'next' starts", await heading(/What should we call you/))

await hear("My name is Riya")
check("the name is filled from 'my name is Riya'", (await page.locator("#name").inputValue()) === "Riya")
await hear("next")
check("then the degree step", await heading(/Where are you in your degree/))

await hear("fifth semester")
check("'fifth semester' picks semester 5",
  (await page.getByRole("button", { name: "Semester 5" }).getAttribute("aria-pressed")) === "true" ||
  (await page.locator('[aria-label="Semester 5"][data-pressed]').count()) > 0)
await page.waitForTimeout(1500) // the earlier courses load
await hear("next")
check("then goals", await heading(/aiming|goal/i))

const firstGoal = (await page.locator('[role="radio"]').first().locator("xpath=ancestor::label[1]").innerText()).split("\n")[0]
await hear(firstGoal)
check(`saying the goal "${firstGoal}" picks it`, (await page.locator('[role="radio"][data-checked]').count()) === 1)
await hear("next")
await page.waitForTimeout(1500)
if (await page.getByText(/One more question/).count()) {
  await hear("the first one")
  await hear("next")
}
const group = await page.locator("[data-voice-group]").first().getAttribute("data-voice-group").catch(() => null)
if (group) {
  await hear(`comfortable with ${group}`)
  const on = await page.locator(`[data-voice-group="${group}"] [data-pressed]`).innerText().catch(() => "")
  check(`'comfortable with ${group}' sets that subject`, /Comfortable/.test(on), on)
}
await hear("next")

// the check: start, then "I don't know" and "next" until it's done
await hear("next")
let questions = 0
for (let i = 0; i < 20; i++) {
  await page.waitForTimeout(800)
  if (await page.getByText(/check done|Nothing to check yet/).count()) break
  if (await page.locator('[role="status"]').filter({ hasText: /Noted|Right|Not this time/ }).count()) {
    await hear("next")
    continue
  }
  if (await page.locator('[data-voice-role="dontknow"]').count()) {
    questions += 1
    await hear("I don't know")
  }
}
check("the check runs by voice ('I don't know', 'next')", questions > 0, `${questions} questions`)
check("each question and result is fetched for the voice", said.some((r) => /^onb:[0-9a-f]+:q1:/.test(r)) &&
  said.some((r) => /^onb:[0-9a-f]+:a1:/.test(r)), said.filter((r) => r.startsWith("onb:")).slice(0, 4).join(" "))
await hear("next")
check("then time", await heading(/How much time|Hours a week/))

await hear("six hours a week")
check("'six hours a week' fills 6", (await page.locator("#hours").inputValue()) === "6")
await hear("25 minutes")
await hear("next")
check("then the last step", await heading(/How should the Professor talk to you/))
check("'Out loud too' shows the choice made at the start",
  (await page.getByRole("checkbox", { name: /Out loud too/ }).getAttribute("aria-checked")) === "true")

await hear("warm and encouraging")
await hear("build my plan")
const done = await page.getByText(/Riya/).first().waitFor({ timeout: 90000 }).then(() => true, () => false)
check("'build my plan' finishes onboarding", done)
await page.waitForTimeout(2000)
const sid = await page.evaluate(() => fetch(`/api/onboarding/${localStorage.getItem("funda-onboarding-draft")?.replace(/"/g, "")}`)
  .then((r) => r.json()).then((d) => d.student_id).catch(() => null))
if (sid) {
  const prefs = await (await page.request.get(`${BASE}/api/students/${sid}/speech`)).json()
  check("the speech choice carries over to the new student", prefs.speech_on === true, JSON.stringify(prefs))
}

await browser.close()
const passed = results.filter(Boolean).length
console.log(`onboarding voice e2e: ${passed} of ${results.length} passed`)
process.exit(passed === results.length ? 0 : 1)
