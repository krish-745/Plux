import assert from "node:assert/strict"
import { readFileSync } from "node:fs"

async function onboardAndAsk(page, web, steps) {
  const button = (name) => page.getByRole("button", { name, exact: true })
  const next = () => button("Continue").click()
  const response = await page.goto(`${web}/start`)
  assert(response?.ok(), "Onboarding did not load")
  const consent = page.locator('[role="checkbox"][data-voice-role="consent"]')
  await consent.nth(0).check()
  await consent.nth(1).check()
  await button("Start").click()
  await page.locator("#name").fill("Egress Fixture")
  await next()
  await button("Semester 5").click()
  await next()
  await page.getByRole("radio").first().click()
  await next()
  await button("None of these yet").click()
  await button("Skip for now").click()
  await page.locator("#hours").fill("6")
  await next()
  await button("Build my plan").click()
  await page.getByRole("heading", { name: /where you start/i }).waitFor({ timeout: 90_000 })
  await button("See my plan").click()
  await page.waitForURL(/\/s\/[^/?]+/)
  steps.push("onboarding complete")

  await page.getByRole("button", { name: /Ask the Professor/ }).click()
  const input = page.locator("#dock-input")
  const question = "What should I study next?"
  await page.getByText(/Loading your conversation/).waitFor({ state: "hidden" })
  await input.fill(question)
  const [turn] = await Promise.all([
    page.waitForResponse((r) => r.url() === `${web}/api/professor/turn/stream` &&
      r.request().method() === "POST", { timeout: 60_000 }),
    input.press("Enter"),
  ])
  await page.getByText(question, { exact: true }).waitFor()
  steps.push("question sent")
  assert(turn.ok(), `Professor stream returned ${turn.status()}`)
  const final = (await turn.text()).split("\n\n").find((part) => /^event: ?final$/m.test(part))
  const data = final?.split("\n").find((line) => line.startsWith("data:"))
  assert(data, "Professor stream ended without a final reply")
  const { text } = JSON.parse(data.slice("data:".length))
  assert(text?.trim(), "Professor returned an empty reply")
  const reply = page.locator('[data-slot="message"][data-align="start"] [data-slot="bubble-content"]')
    .filter({ hasText: text }).last()
  await reply.waitFor({ timeout: 15_000 })
  assert.equal((await reply.innerText()).trim(), text.trim())
  steps.push("Professor reply visible")
}

async function openAdminer(page, adminer, db, steps) {
  const response = await page.goto(adminer)
  assert(response?.ok(), "Adminer did not load")
  const field = (name) => page.locator(`[name="auth[${name}]"]`)
  await field("driver").selectOption("pgsql")
  await field("server").fill("db")
  await field("username").fill(db.POSTGRES_USER)
  await field("password").fill(db.POSTGRES_PASSWORD)
  await field("db").fill(db.POSTGRES_DB)
  await page.getByRole("button", { name: "Login", exact: true }).click()
  await page.getByRole("link", { name: "SQL command", exact: true }).waitFor()
  steps.push("Adminer database viewer opened")
  // Allow checks scheduled just after viewer startup to issue their requests.
  await page.waitForTimeout(3000)
}

export async function browserJourney(chromium, web, adminer, netLog, db) {
  const seen = new Set()
  const outside = new Set()
  const steps = []
  const failures = []
  const local = new Set([web, adminer])
  function observe(raw) {
    const url = new URL(raw)
    if (!["http:", "https:", "ws:", "wss:"].includes(url.protocol)) return
    seen.add(url.host)
    const origin = url.origin.replace(/^ws/, "http")
    if (!local.has(origin)) outside.add(url.host)
  }
  const browser = await chromium.launch({
    headless: true, channel: process.env.E2E_CHANNEL || undefined,
    args: [`--log-net-log=${netLog}`, "--no-proxy-server"],
  })
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
    context.on("request", (request) => observe(request.url()))
    context.on("page", (page) => page.on("websocket", (socket) => observe(socket.url())))
    try {
      await onboardAndAsk(await context.newPage(), web, steps)
    } catch (error) {
      failures.push(`Student journey: ${error.message}`)
    }
    await openAdminer(await context.newPage(), adminer, db, steps)
  } catch (error) {
    failures.push(`Adminer journey: ${error.message}`)
  } finally {
    await browser.close()
  }
  try {
    // Chromium NetLog also sees requests made outside Playwright's page targets.
    const { constants, events } = JSON.parse(readFileSync(netLog, "utf8"))
    assert(events.length, "Chromium network log is empty")
    const types = constants.logEventTypes
    const resolverHosts = new Set()
    for (const { type, params } of events) {
      if (type === types.URL_REQUEST_START_JOB && params?.url) observe(params.url)
      if (type === types.HOST_RESOLVER_MANAGER_REQUEST && params?.host) {
        const value = params.host
        const host = new URL(value.includes("://") ? value : `http://${value}`).hostname
        resolverHosts.add(host)
      }
    }
    for (const host of resolverHosts) {
      seen.add(host)
      if (host !== "127.0.0.1") outside.add(host)
    }
  } catch (error) {
    failures.push(`Chromium capture incomplete: ${error.message}`)
  }
  if (outside.size) failures.push(`Browser outside hosts: ${[...outside].sort().join(", ")}`)
  return { steps, seen: [...seen].sort(), outside: [...outside].sort(), failures }
}
