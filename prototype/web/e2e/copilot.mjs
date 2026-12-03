// Part 9, revised 2026-11-29: the Professor suggests a move and the student decides. "open my plan history" shows a
// suggestion card and moves nothing; Open moves the screen and, on a wide screen, the dock stays open beside it; Stay
// here moves nothing; with "open things without asking" on, a countdown shows and Cancel stops the move; when it runs,
// Undo returns to the previous route and scroll; `focus` outlines a semester card for about 2 seconds.
// Run: node e2e/copilot.mjs [http://localhost:3000] [S028]
import { chromium } from "playwright"

const BASE = process.argv[2] || "http://localhost:3000"
const SID = process.argv[3] || "S028"
const KEY = "funda.copilot.moves.v2.text"
const browser = await chromium.launch({ channel: process.env.E2E_CHANNEL || "chrome" })
const page = await (await browser.newContext({ viewport: { width: 1280, height: 640 } })).newPage()
page.on("console", (m) => m.type() === "error" && console.log("page error:", m.text().slice(0, 200)))
const results = []
const check = (name, ok, note = "") => {
  results.push(ok)
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${note ? `  ${note}` : ""}`)
}
const dockOpen = () => page.locator("#dock-input").isVisible().catch(() => false)

async function open(url) {
  await page.goto(url, { waitUntil: "domcontentloaded" })
  await page.getByRole("heading", { name: "Your plan" }).waitFor({ timeout: 60000 })
  await page.waitForTimeout(1500) // the tab's data
}

async function ask(text) {
  if (!(await dockOpen())) await page.getByRole("button", { name: /Ask the Professor/ }).click()
  const box = page.locator("#dock-input")
  await box.waitFor()
  await page.getByText("Loading your conversation…").waitFor({ state: "detached", timeout: 15000 }).catch(() => {})
  await box.fill(text)
  await box.press("Enter")
}

const card = () => page.locator("[data-suggestion]").last()

// 1. default: a suggestion, nothing moves
await open(`${BASE}/s/${SID}/plan?tab=week`)
await page.evaluate((k) => localStorage.removeItem(k), KEY)
await ask("open my plan history")
const shown = await card().waitFor({ timeout: 15000 }).then(() => true, () => false)
check("the move shows as a suggestion card", shown, shown ? await card().innerText() : "")
await page.waitForTimeout(MOVE_WAIT())
check("by default nothing moves without a tap", page.url().includes("tab=week"), page.url())

// 2. Open: "Opening plan history…" shows first (2026-11-30), then the screen moves, the dock stays open beside it
const pill = () => page.locator("[data-move-pill]")
const tapped = Date.now()
await card().getByRole("button", { name: "Open" }).click()
const pillFirst = await pill().waitFor({ timeout: 2000 }).then(() => true, () => false)
check("a tap on Open announces the move before it happens", pillFirst && page.url().includes("tab=week"),
  pillFirst ? await pill().innerText() : "no pill")
const moved = await page.waitForURL(/tab=history/, { timeout: 8000 }).then(() => true, () => false)
check("the move waits about 450 ms behind the announcement", Date.now() - tapped >= 400, `${Date.now() - tapped} ms`)
check("Open moves the screen", moved, page.url())
check("on a wide screen the dock stays open beside the page", await dockOpen())

// 2b. Cancel on the announcement stops a tapped move
await open(`${BASE}/s/${SID}/plan?tab=week`)
await ask("open my plan history")
await card().waitFor({ timeout: 15000 })
await card().getByRole("button", { name: "Open" }).click()
await pill().getByRole("button", { name: "Cancel" }).click()
await page.waitForTimeout(1200)
check("Cancel on the announcement stops the move", page.url().includes("tab=week"), page.url())

// 3. Stay here
await open(`${BASE}/s/${SID}/plan?tab=week`)
await ask("open my plan history")
await card().waitFor({ timeout: 15000 })
await card().getByRole("button", { name: "Stay here" }).click()
await page.waitForTimeout(800)
check("Stay here moves nothing and folds the card", page.url().includes("tab=week") && (await page.locator("[data-suggestion]").count()) === 0, page.url())

// 4. setting on: a countdown with Cancel
await page.evaluate((k) => localStorage.setItem(k, "on"), KEY)
await ask("open my plan history")
const counting = await page.locator('[data-suggestion="countdown"]').waitFor({ timeout: 15000 }).then(() => true, () => false)
check("with the setting on, a countdown shows first", counting)
const auto = await page.locator('[data-move-pill="auto"]').waitFor({ timeout: 3000 }).then(() => true, () => false)
check("the countdown also shows on the pill at the top", auto)
await page.locator('[data-suggestion="countdown"]').getByRole("button", { name: "Cancel" }).click()
await page.waitForTimeout(4000)
check("Cancel stops the move", page.url().includes("tab=week"), page.url())

// 5. setting on, no cancel: it runs, and Undo comes back
await page.evaluate(() => window.scrollTo({ top: 120 }))
await page.waitForTimeout(300)
const y0 = await page.evaluate(() => window.scrollY)
await ask("open my plan history")
const ran = await page.waitForURL(/tab=history/, { timeout: 12000 }).then(() => true, () => false)
check("after the countdown the move runs", ran, page.url())
await page.getByRole("button", { name: "Undo" }).click()
const back = await page.waitForURL(/tab=week/, { timeout: 5000 }).then(() => true, () => false)
await page.waitForTimeout(800)
const y1 = await page.evaluate(() => window.scrollY)
check("Undo returns to the previous route and scroll", back && Math.abs(y1 - y0) <= 4, `${page.url()} ${y0} -> ${y1}`)

// 6. focus on a semester card (setting still on)
await open(`${BASE}/s/${SID}/plan?tab=semester`)
const first = await page.locator('[data-ai-id^="plan.semester."]').first().getAttribute("data-ai-id")
const n = first?.split(".")[2]
await ask(`show me semester ${n}`)
const target = page.locator(`[data-ai-id="${first}"]`)
const lit = await target.locator("xpath=self::*[@data-ai-focus]").waitFor({ timeout: 12000 }).then(() => true, () => false)
check(`focus outlines ${first}`, lit)
await page.waitForTimeout(2600)
check("the outline goes after about 2 seconds", (await target.getAttribute("data-ai-focus")) === null)

// 7. a phone-sized screen: the dock covers the page, the announcement still shows above it
const phone = await (await browser.newContext({ viewport: { width: 390, height: 780 } })).newPage()
await phone.goto(`${BASE}/s/${SID}/plan?tab=week`, { waitUntil: "domcontentloaded" })
await phone.getByRole("heading", { name: "Your plan" }).waitFor({ timeout: 60000 })
await phone.evaluate((k) => localStorage.setItem(k, "on"), KEY)
await phone.getByRole("button", { name: /Ask the Professor/ }).click()
await phone.getByText("Loading your conversation…").waitFor({ state: "detached", timeout: 15000 }).catch(() => {})
await phone.locator("#dock-input").fill("open my plan history")
await phone.locator("#dock-input").press("Enter")
const seen = await phone.locator('[data-move-pill="auto"]').waitFor({ state: "visible", timeout: 15000 }).then(() => true, () => false)
check("on a phone the announcement is visible during the countdown", seen)
if (seen) {
  // the dock is a modal sheet on a phone: the pill above it must still take a tap
  await phone.locator('[data-move-pill="auto"]').getByRole("button", { name: "Cancel" }).click({ timeout: 3000 }).catch(() => {})
  await phone.waitForTimeout(4000)
  check("on a phone Cancel on the announcement stops the move", phone.url().includes("tab=week"), phone.url())
}
await phone.evaluate((k) => localStorage.removeItem(k), KEY)

await page.evaluate((k) => localStorage.removeItem(k), KEY)
await browser.close()
const passed = results.filter(Boolean).length
console.log(`copilot e2e: ${passed} of ${results.length} passed`)
process.exit(passed === results.length ? 0 : 1)

function MOVE_WAIT() {
  return 4500 // longer than the delay plus the countdown, so a move that wrongly ran would have happened
}
