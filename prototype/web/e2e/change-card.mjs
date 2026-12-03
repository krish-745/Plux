// A plan change asked for in chat waits for Accept or Reject (TIER-2; case 6 off by default since 2026-11-29).
// "set my hours to N" shows a Change card marked Waiting for you and the plan doesn't move; the Plan screen lists it;
// Accept applies it and the card says Applied with Undo; a second request rejected with a reason says Rejected.
// Run: node e2e/change-card.mjs [http://localhost:3000] [S030]
import { chromium } from "playwright"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S030"
const API = `${BASE}/api`
const browser = await chromium.launch({ channel: process.env.E2E_CHANNEL || "chrome" })
const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } })
const page = await ctx.newPage()
page.on("console", (m) => m.type() === "error" && console.log("page error:", m.text().slice(0, 200)))
const results = []
const check = (name, ok, note = "") => {
  results.push(ok)
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${note ? `  ${note}` : ""}`)
}
const hours = async () => (await (await ctx.request.get(`${API}/students`)).json()).find((s) => s.id === SID).weekly_hours
const version = async () => (await (await ctx.request.get(`${API}/students/${SID}/plan-log?limit=1`)).json()).entries[0].version

const IN_DOCK = '[data-slot="sheet-content"] [aria-label="Plan change"]'

/** Ask, then wait for a new Change card in the chat (the thread may hold older ones). */
async function askForCard(text) {
  if (!(await page.locator("#dock-input").isVisible().catch(() => false)))
    await page.getByRole("button", { name: /Ask the Professor/ }).click()
  await page.getByText("Loading your conversation…").waitFor({ state: "detached", timeout: 15000 }).catch(() => {})
  await page.waitForTimeout(500)
  const before = await page.locator(IN_DOCK).count()
  await ask(text)
  const ok = await page
    .waitForFunction((a) => document.querySelectorAll(a[0]).length > a[1], [IN_DOCK, before], { timeout: 30000 })
    .then(() => true, () => false)
  await page.waitForTimeout(500)
  return ok ? page.locator(IN_DOCK).last() : null
}

async function ask(text) {
  if (!(await page.locator("#dock-input").isVisible().catch(() => false)))
    await page.getByRole("button", { name: /Ask the Professor/ }).click()
  const box = page.locator("#dock-input")
  await box.waitFor()
  await page.getByText("Loading your conversation…").waitFor({ state: "detached", timeout: 15000 }).catch(() => {})
  await box.fill(text)
  await box.press("Enter")
}

// speech off for this run, so typed turns aren't slowed by the speech model loading
const speech0 = (await (await ctx.request.get(`${API}/students/${SID}/speech`)).json()).speech_on
await ctx.request.post(`${API}/students/${SID}/speech`, { data: { speech_on: false } })
// leftovers from an earlier run would answer "set my hours" instead of a fresh card
for (const p of await (await ctx.request.get(`${API}/students/${SID}/proposals`)).json())
  await ctx.request.post(`${API}/students/${SID}/proposals/${p.id}/decline`, { data: { reason: "something_else" } })
const h0 = await hours()
const v0 = await version()
const want = h0 === 7 ? 9 : 7

await page.goto(`${BASE}/s/${SID}/plan`, { waitUntil: "domcontentloaded" })
await page.getByRole("heading", { name: "Your plan" }).waitFor({ timeout: 60000 })
const card = await askForCard(`set my hours to ${want}`)
const shown = !!card
check("a chat request shows a Change card", shown)
check("the card says Waiting for you", shown && (await card.innerText()).includes("Waiting for you"))
check("nothing changed before the tap", (await hours()) === h0 && (await version()) === v0, `hours ${await hours()}`)

// the Plan screen lists it too
await page.keyboard.press("Escape").catch(() => {})
await page.locator("#dock-input").waitFor({ state: "hidden", timeout: 5000 }).catch(() => {})
const listed = await page.locator('[data-ai-id="plan.pending"]').waitFor({ timeout: 10000 }).then(() => true, () => false)
check("the Plan screen shows the change waiting", listed)

// Accept in the chat
if (!(await page.locator("#dock-input").isVisible().catch(() => false)))
  await page.getByRole("button", { name: /Ask the Professor/ }).click()
const chatCard = page.locator(IN_DOCK).last()
await chatCard.waitFor({ timeout: 15000 })
await page.waitForTimeout(800) // the thread reloads when the dock opens
await chatCard.getByRole("button", { name: "Accept" }).click()
const applied = await chatCard.locator('xpath=self::*[@data-change-state="applied"]').waitFor({ timeout: 30000 }).then(() => true, () => false)
check("Accept applies it and the card says Applied", applied, await chatCard.getAttribute("data-change-state"))
check("the plan moved: new hours and a new version", (await hours()) === want && (await version()) > v0, `hours ${await hours()}`)
check("the applied card carries Undo", await chatCard.getByRole("button", { name: "Undo" }).isVisible())

// Reject a second one, with a reason
await askForCard(`set my hours to ${h0}`)
const second = page.locator('[data-slot="sheet-content"] [aria-label="Plan change"][data-change-state="waiting"]').last()
await second.waitFor({ timeout: 30000 })
await second.getByRole("button", { name: "Reject" }).click()
await second.getByRole("button", { name: "Not enough time" }).click()
const rejected = await page
  .locator('[data-slot="sheet-content"] [aria-label="Plan change"][data-change-state="rejected"]')
  .last()
  .waitFor({ timeout: 15000 })
  .then(() => true, () => false)
check("Reject with a reason says Rejected", rejected)
check("a rejected change leaves the plan as it was", (await hours()) === want)

// put the student back the way they were
await ctx.request.post(`${API}/students/${SID}/profile`, { data: { hours_per_week: h0 } })
await ctx.request.post(`${API}/students/${SID}/speech`, { data: { speech_on: speech0 } })
await browser.close()
const passed = results.filter(Boolean).length
console.log(`change-card e2e: ${passed} of ${results.length} passed`)
process.exit(passed === results.length ? 0 : 1)
