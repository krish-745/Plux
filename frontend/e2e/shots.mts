/**
 * Screenshots of every student screen on /mvp, for design review, plus contact sheets.
 *
 *   pnpm shots [--app <frontend dir>] [--out <dir>] [--port 5292]
 *
 * It starts `next dev` from <app> (default: this frontend) on its own port, captures each screen at 1440x900
 * (desktop) as <screen>-desktop.png, adds <screen>-desktop-full.png for any screen that
 * scrolls, then builds sheets/<group>-<size>-<n>.png (at most 6 labelled tiles each). Output defaults to
 * e2e/out/shots/<short hash of the app's HEAD>/ (gitignored). Every request that leaves the app is blocked.
 * A screen the build doesn't have, or a control that isn't there, is listed in failed.txt and not captured.
 * Runs on Node 22's own type stripping: erasable TypeScript only.
 */
import { chromium, type Browser, type BrowserContext, type Page } from '@playwright/test'
import { spawn, execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

/* ── arguments ─────────────────────────────────────────────── */
const arg = (name: string, fallback: string) => {
  const i = process.argv.indexOf(`--${name}`)
  return i > 0 && process.argv[i + 1] ? process.argv[i + 1]! : fallback
}
export const APP = resolve(arg('app', '.'))
export const PORT = Number(arg('port', '5292'))
export const BASE = `http://localhost:${PORT}`
export const HASH = execFileSync('git', ['-C', APP, 'rev-parse', '--short', 'HEAD']).toString().trim()
const OUT = resolve(arg('out', join(import.meta.dirname, 'out', 'shots', HASH)))
/** --only <regex>: capture just the matching screens and keep the rest of the folder. */
export const ONLY = new RegExp(arg('only', '.'))
/** --scale: device pixels per CSS pixel for every capture (default 2, a retina screen). */
const SCALE = Number(arg('scale', '2'))
export const SIZES = [{ name: 'desktop', width: 1440, height: 900 }] as const
export type Size = (typeof SIZES)[number]

/* ── what a screen is ──────────────────────────────────────── */
/** The label of the prototype nav link that is "on": tells which screen the app actually shows. */
type Shows = 'Landing' | 'Home' | 'Plan' | 'You' | 'Board' | 'Lessons' | 'Admin' | 'Fork' | 'Arena' | 'Notebook'
export interface Shot {
  id: string
  group: 'home' | 'plan' | 'lessons-board' | 'cards' | 'you' | 'landing-admin' | 'arena-notebook'
  /** Where the screen lives; later entries are where an older build keeps the same screen. */
  hash: string | string[]
  shows: Shows | Shows[]
  /** The Board's first-run flag is left unset. */
  firstRun?: boolean
  /** Moves a student makes before the capture. Throwing means "this build can't". */
  go?: (p: Page) => Promise<void>
  settle?: number
}

const T = 8_000
const appears = (l: import('@playwright/test').Locator, ms: number) => l.waitFor({ state: 'visible', timeout: ms }).then(() => true, () => false)
async function press(p: Page | import('@playwright/test').Locator, name: string | RegExp, roles: ('radio' | 'tab' | 'button' | 'link')[] = ['tab', 'radio', 'button', 'link']) {
  for (const role of roles) {
    const el = p.getByRole(role, { name, exact: typeof name === 'string' }).first()
    if (await el.isVisible().catch(() => false)) return el.click({ timeout: 5_000 })
  }
  throw new Error(`no control "${name}"`)
}
const planView = (p: Page, name: string) => press(p.locator('.mv-plan-nav'), name)
/** The lesson: #lessons/bst where the build has it, otherwise the original Board's own path to the same lesson. */
async function openLesson(p: Page) {
  const idle = p.getByRole('button', { name: /Binary search trees/ })
  if (await appears(idle, 4_000)) await idle.click()
  const guess = p.getByRole('button', { name: 'Not sure' })
  if (await appears(guess, 8_000)) await guess.click()
}
async function toQuestion(p: Page) {
  await openLesson(p)
  await p.getByRole('button', { name: 'Right of 6', exact: true }).first().waitFor({ state: 'visible', timeout: 60_000 })
}

/** Types a line in the Board's message box and sends it, the way a student answers without tapping. */
async function typeLine(p: Page, text: string) {
  const box = p.getByLabel('Your message')
  const ready = async () => (await box.isVisible().catch(() => false)) && (await box.isEditable().catch(() => false))
  if (!(await ready())) {
    /* The Board's own shortcut ("Type, or press /"), then its Type button. */
    await p.keyboard.press('/')
    await p.waitForTimeout(700)
    if (!(await ready())) await press(p, 'Type', ['button']).catch(() => {})
    await p.waitForTimeout(700)
  }
  /* Forced only if the box is still collapsed: the words still reach the Board the same way. */
  await box.fill(text, { timeout: T, force: !(await ready()) })
  await box.press('Enter')
  await p.waitForTimeout(300)
  const send = p.getByRole('button', { name: 'Send' })
  if ((await box.inputValue().catch(() => '')) === text) await send.click({ timeout: 3_000 }).catch(() => send.dispatchEvent('click'))
}
/** On from an answer to the end card: any unseen variant gets an answer, the say-back gets the rule. */
async function toEnd(p: Page) {
  const end = p.getByRole('link', { name: 'Back to today' })
  let said = false
  for (let i = 0; i < 120 && !(await end.isVisible().catch(() => false)); i++) {
    const choices = p.getByRole('group', { name: 'Your answer' }).getByRole('button')
    /* Newer builds take the answer on the drawing's "?" spots instead of option buttons. */
    const spots = p.locator('svg[role="img"] [role="button"]')
    if (await choices.first().isVisible().catch(() => false)) await choices.first().click().catch(() => {})
    else if (await spots.first().isVisible().catch(() => false)) {
      await spots.first().focus().catch(() => {})
      await p.keyboard.press('Enter')
    }
    else if (!said && /own words|one line/i.test((await p.getByLabel('Your message').getAttribute('placeholder').catch(() => '')) ?? '')) {
      await typeLine(p, 'Compare at each node: smaller goes left, bigger goes right, until an empty spot.')
      said = true
    }
    await p.waitForTimeout(500)
  }
  await end.waitFor({ state: 'visible', timeout: T })
}

export const SHOTS: Shot[] = [
  { id: 'landing', group: 'landing-admin', hash: 'landing', shows: 'Landing' },
  { id: 'admin', group: 'landing-admin', hash: 'admin', shows: 'Admin' },
  { id: 'fork', group: 'landing-admin', hash: 'fork', shows: 'Fork' },

  { id: 'today', group: 'home', hash: 'today', shows: 'Home' },
  { id: 'today-deck', group: 'home', hash: 'today/deck', shows: 'Home' },
  { id: 'today-changes', group: 'home', hash: 'today/changes', shows: 'Home', go: (p) => p.getByRole('heading', { name: 'What I changed' }).waitFor({ timeout: T }) },
  { id: 'today-coming', group: 'home', hash: 'today/coming', shows: 'Home', go: (p) => p.getByRole('heading', { name: 'Coming up', level: 1 }).waitFor({ timeout: T }) },
  { id: 'today-cards', group: 'home', hash: 'today/cards', shows: 'Home', go: (p) => p.getByRole('heading', { name: /^Your cards/, level: 1 }).waitFor({ timeout: T }) },
  { id: 'dock-open', group: 'home', hash: 'today', shows: 'Home', settle: 1_200, go: (p) => press(p, 'Ask your professor', ['button']) },

  { id: 'plan-today', group: 'plan', hash: 'map', shows: 'Plan', go: (p) => planView(p, 'Today') },
  { id: 'plan-week', group: 'plan', hash: 'map', shows: 'Plan', go: (p) => planView(p, 'This week') },
  { id: 'plan-trail', group: 'plan', hash: 'map', shows: 'Plan', go: (p) => planView(p, 'Trail') },
  { id: 'plan-goals', group: 'plan', hash: 'map', shows: 'Plan', go: (p) => planView(p, 'Goals') },
  { id: 'plan-degree', group: 'plan', hash: 'map', shows: 'Plan', go: (p) => planView(p, 'Degree') },
  {
    id: 'plan-skills', group: 'plan', hash: 'map', shows: 'Plan',
    go: async (p) => {
      const tab = p.getByRole('tab', { name: 'Skills', exact: true })
      if (await tab.isVisible().catch(() => false)) return tab.click()
      await planView(p, 'Degree')
      await press(p, /skills/i, ['button'])
    }
  },
  { id: 'plan-history', group: 'plan', hash: 'map', shows: 'Plan', go: (p) => press(p, 'History', ['tab', 'button']) },

  { id: 'cards-small', group: 'cards', hash: 'map', shows: 'Plan', go: (p) => planView(p, 'Cards') },
  {
    id: 'card-open', group: 'cards', hash: 'today', shows: 'Home', settle: 1_500,
    go: async (p) => {
      if (await p.getByRole('link', { name: /cards proven|Your cards/ }).first().isVisible().catch(() => false)) await p.evaluate(() => (location.hash = 'today/cards'))
      const card = p.getByRole('region', { name: 'Your cards' }).getByRole('button').first()
      await card.focus({ timeout: T })
      await p.keyboard.press('Enter')
      await p.getByRole('dialog').waitFor({ timeout: T })
    }
  },

  {
    id: 'card-open-plan', group: 'cards', hash: 'map', shows: 'Plan', settle: 1_500,
    go: async (p) => {
      await planView(p, 'Cards')
      await p.locator('.jt').getByRole('button', { name: /: (Proven|In progress|Shaky|Not started)/ }).first().click({ timeout: T })
    }
  },
  { id: 'lessons', group: 'lessons-board', hash: 'lessons', shows: 'Lessons' },
  { id: 'lesson-first-run', group: 'lessons-board', hash: ['board/bst', 'lessons/bst', 'board'], shows: ['Board', 'Lessons'], firstRun: true, settle: 2_500 },
  { id: 'lesson-start', group: 'lessons-board', hash: ['board/bst', 'lessons/bst', 'board'], shows: ['Board', 'Lessons'], settle: 4_000, go: openLesson },
  {
    id: 'lesson-drawer', group: 'lessons-board', hash: ['board/bst', 'lessons/bst', 'board'], shows: ['Board', 'Lessons'], settle: 1_200,
    go: async (p) => {
      await openLesson(p)
      await p.waitForTimeout(3_000)
      await press(p, 'Words and notes', ['button'])
    }
  },
  { id: 'lesson-question', group: 'lessons-board', hash: ['board/bst', 'lessons/bst', 'board'], shows: ['Board', 'Lessons'], settle: 1_500, go: toQuestion },
  {
    id: 'lesson-typed', group: 'lessons-board', hash: ['board/bst', 'lessons/bst', 'board'], shows: ['Board', 'Lessons'], settle: 3_500,
    go: async (p) => {
      await toQuestion(p)
      await typeLine(p, 'right of 6')
    }
  },
  {
    id: 'lesson-end', group: 'lessons-board', hash: ['board/bst', 'lessons/bst', 'board'], shows: ['Board', 'Lessons'], settle: 2_500,
    go: async (p) => {
      await toQuestion(p)
      await typeLine(p, 'right of 6')
      await toEnd(p)
    }
  },
  { id: 'board', group: 'lessons-board', hash: 'board', shows: 'Board' },

  { id: 'arena', group: 'arena-notebook', hash: 'arena', shows: 'Arena' },
  { id: 'notebook', group: 'arena-notebook', hash: 'notebook/ds', shows: 'Notebook' },
  { id: 'notebook-history', group: 'arena-notebook', hash: 'notebook/ds/history', shows: 'Notebook' },
  { id: 'you-know', group: 'you', hash: 'you', shows: 'You' },
  { id: 'you-proof', group: 'you', hash: 'you', shows: 'You', go: (p) => press(p, 'Your proof') },
  { id: 'you-keep', group: 'you', hash: 'you', shows: 'You', go: (p) => press(p, 'What I keep') },
  { id: 'you-settings', group: 'you', hash: 'you', shows: 'You', go: (p) => press(p, 'Settings') }
]

async function shows(p: Page, want: Shows | Shows[], hashes: string[]) {
  const nav = p.locator('nav[aria-label="Prototype screens"] a.on').first()
  if (await nav.count()) return ([] as Shows[]).concat(want).includes(((await nav.textContent().catch(() => '')) ?? '').trim() as Shows)
  /* Newer builds hide the screen strip unless ?dev: the hash the app kept says where it is. */
  const at = await p.evaluate(() => location.hash.slice(1))
  return hashes.some((h) => at === h || at.startsWith(`${h}/`))
}

/* ── the server ────────────────────────────────────────────── */
export async function serve() {
  if (process.argv.includes('--reuse-server')) {
    if (!(await fetch(`${BASE}/mvp`)).ok) throw new Error(`No running app at ${BASE}/mvp`)
    return () => {}
  }
  const next = join(APP, 'node_modules', '.bin', 'next')
  if (!existsSync(next)) throw new Error(`No next binary in ${APP}; run pnpm install there first`)
  const proc = spawn(next, ['dev', '--webpack', '-H', 'localhost', '-p', String(PORT)], { cwd: APP, env: { ...process.env, NEXT_TELEMETRY_DISABLED: '1' }, stdio: 'ignore', detached: true })
  for (let i = 0; i < 240; i++) {
    try {
      if ((await fetch(`${BASE}/mvp`)).ok && proc.pid) return () => process.kill(-proc.pid!)
    } catch {
      /* not up yet */
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  process.kill(-proc.pid!)
  throw new Error('next dev did not start')
}

/* ── capture ───────────────────────────────────────────────── */
export async function context(browser: Browser, size: Size, firstRun: boolean): Promise<BrowserContext> {
  const ctx = await browser.newContext({ viewport: { width: size.width, height: size.height }, deviceScaleFactor: SCALE, serviceWorkers: 'block' })
  await ctx.route('**/*', (route) => {
    const url = new URL(route.request().url())
    return url.origin === BASE || ['data:', 'blob:'].includes(url.protocol) ? route.continue() : route.abort('blockedbyclient')
  })
  await ctx.addInitScript((first: boolean) => {
    if (sessionStorage.getItem('shots-seeded')) return
    sessionStorage.setItem('shots-seeded', '1')
    localStorage.clear()
    localStorage.setItem('funda-persona', 'sde')
    sessionStorage.setItem('funda-door-q', '1')
    if (first) sessionStorage.removeItem('funda-board-intro')
    else sessionStorage.setItem('funda-board-intro', '1')
  }, firstRun)
  return ctx
}

/** Opens a screen and makes the student's moves; throws when this build can't show it. */
export async function visit(page: Page, s: Shot) {
  const hashes = ([] as string[]).concat(s.hash)
  await page.goto(`${BASE}/mvp#${hashes[0]}`, { waitUntil: 'load', timeout: 90_000 })
  await page.waitForTimeout(2_000)
  for (const h of hashes.slice(1)) {
    if (await shows(page, s.shows, hashes)) break
    await page.evaluate((x) => (location.hash = x), h)
    await page.waitForTimeout(1_500)
  }
  if (!(await shows(page, s.shows, hashes))) throw new Error(`this build has no #${hashes.join(' or #')} (it showed another screen)`)
  if (s.go) await s.go(page)
  await page.waitForTimeout(s.settle ?? 900)
}

async function capture(browser: Browser, s: Shot, size: Size, failed: string[]) {
  const ctx = await context(browser, size, !!s.firstRun)
  const page = await ctx.newPage()
  const name = `${s.id}-${size.name}`
  try {
    await visit(page, s)
    await page.screenshot({ path: join(OUT, `${name}.png`), fullPage: false })
    const tall = await page.evaluate(() => document.documentElement.scrollHeight > innerHeight + 8)
    if (tall) await page.screenshot({ path: join(OUT, `${name}-full.png`), fullPage: true })
    writeFileSync(join(OUT, `${name}.details.json`), JSON.stringify(await page.evaluate(details)))
    process.stdout.write('.')
  } catch (e) {
    failed.push(`${name}: ${((e as Error).message ?? String(e)).split('\n')[0]}`)
    process.stdout.write('x')
  } finally {
    await ctx.close()
  }
}

/* ── details: where to look closely ────────────────────────── */
interface Spot { x: number; y: number; kind: string; what: string }
/**
 * 6 to 8 points in the viewport worth a 300% look: line ends and joints (SVG strokes such as the Journey tree's
 * connectors), icon-and-text alignment, rounded corners, and borders where two boxes meet. Spread out, so no two
 * crops show the same place. Runs in the page.
 */
function details(): Spot[] {
  const W = innerWidth
  const H = innerHeight
  const off = (el: Element) => !!el.closest('nav[aria-label="Prototype screens"], [aria-hidden="true"]')
  const vis = (r: DOMRect) => r.width > 0 && r.height > 0 && r.right > 0 && r.bottom > 0 && r.left < W && r.top < H
  const inView = (x: number, y: number) => x > 8 && y > 8 && x < W - 8 && y < H - 8
  const shown = (el: Element) => {
    const cs = getComputedStyle(el)
    return cs.visibility !== 'hidden' && cs.display !== 'none' && Number(cs.opacity) > 0.05
  }
  const label = (el: Element) => {
    const cls = (el.getAttribute('class') ?? '').split(/\s+/)[0]
    const t = (el.getAttribute('aria-label') ?? (el.textContent ?? '')).replace(/\s+/g, ' ').trim().slice(0, 28)
    return `${el.tagName.toLowerCase()}${cls ? '.' + cls : ''}${t ? ` "${t}"` : ''}`
  }
  const pools: Record<string, Spot[]> = { joint: [], 'line end': [], 'icon + text': [], corner: [], 'borders meet': [] }
  const boxes = [...document.querySelectorAll('body *')].filter((el) => !off(el) && el.tagName !== 'svg' && !el.closest('svg') && shown(el)).map((el) => ({ el, r: el.getBoundingClientRect() })).filter((b) => vis(b.r) && b.r.width < W * 0.9)

  /* Line ends and joints: the two ends of every visible stroke. */
  for (const el of document.querySelectorAll('svg line, svg path, svg polyline')) {
    if (off(el) || !shown(el)) continue
    const g = el as SVGGeometryElement
    const cs = getComputedStyle(g)
    if (cs.stroke === 'none' || parseFloat(cs.strokeWidth) <= 0) continue
    let len = 0
    try { len = g.getTotalLength() } catch { continue }
    const m = g.getScreenCTM()
    if (!m || len < 12) continue
    for (const at of [0, len]) {
      const p = g.getPointAtLength(at).matrixTransform(m)
      if (!inView(p.x, p.y)) continue
      const near = boxes.find((b) => Math.abs(b.r.left - p.x) < 8 || Math.abs(b.r.right - p.x) < 8 || Math.abs(b.r.top - p.y) < 8 || Math.abs(b.r.bottom - p.y) < 8 ? p.x > b.r.left - 8 && p.x < b.r.right + 8 && p.y > b.r.top - 8 && p.y < b.r.bottom + 8 : false)
      if (near) pools.joint!.push({ x: p.x, y: p.y, kind: 'joint', what: `${label(g.ownerSVGElement ?? g)} meets ${label(near.el)}` })
      else pools['line end']!.push({ x: p.x, y: p.y, kind: 'line end', what: label(g.ownerSVGElement ?? g) })
    }
  }
  /* Icon and text side by side in one control. */
  for (const el of document.querySelectorAll('button, a, [role=button], [role=tab], li, label')) {
    if (off(el) || !shown(el)) continue
    const icon = el.querySelector(':scope svg, :scope img')
    const text = (el.textContent ?? '').trim()
    if (!icon || !text) continue
    const ir = icon.getBoundingClientRect()
    const r = el.getBoundingClientRect()
    if (!vis(ir) || ir.width > 48) continue
    if (inView(ir.right, ir.top + ir.height / 2)) pools['icon + text']!.push({ x: Math.min(ir.right + 20, r.right - 10), y: ir.top + ir.height / 2, kind: 'icon + text', what: label(el) })
  }
  /* Rounded corners on boxes that have a border or a fill. */
  for (const { el, r } of boxes) {
    const cs = getComputedStyle(el)
    const radius = parseFloat(cs.borderTopLeftRadius)
    const edged = parseFloat(cs.borderTopWidth) > 0 || (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && cs.backgroundColor !== 'transparent')
    if (radius >= 4 && edged && r.width > 40 && r.height > 24 && inView(r.left, r.top)) pools.corner!.push({ x: r.left + 6, y: r.top + 6, kind: 'corner', what: label(el) })
  }
  /* Borders where two boxes meet: siblings with a border whose edges touch. */
  for (const { el, r } of boxes) {
    const cs = getComputedStyle(el)
    if (!(parseFloat(cs.borderBottomWidth) > 0 || parseFloat(cs.borderRightWidth) > 0)) continue
    const next = el.nextElementSibling
    if (!next || !shown(next)) continue
    const n = next.getBoundingClientRect()
    if (!vis(n)) continue
    if (Math.abs(n.top - r.bottom) <= 2 && n.left < r.right && n.right > r.left && inView(Math.max(r.left, n.left) + 12, r.bottom)) pools['borders meet']!.push({ x: Math.max(r.left, n.left) + 12, y: r.bottom, kind: 'borders meet', what: `${label(el)} / ${label(next)}` })
    else if (Math.abs(n.left - r.right) <= 2 && n.top < r.bottom && n.bottom > r.top && inView(r.right, Math.max(r.top, n.top) + 12)) pools['borders meet']!.push({ x: r.right, y: Math.max(r.top, n.top) + 12, kind: 'borders meet', what: `${label(el)} / ${label(next)}` })
  }
  /* Take in turn from each kind, joints first, keeping crops 70px apart, up to 8. */
  const out: Spot[] = []
  const far = (p: Spot) => out.every((q) => Math.hypot(p.x - q.x, p.y - q.y) > 70)
  const order = ['joint', 'line end', 'icon + text', 'borders meet', 'corner']
  for (let round = 0; out.length < 8 && round < 8; round++) {
    for (const k of order) {
      const p = pools[k]!.find(far)
      if (p && out.length < 8) out.push(p)
    }
  }
  return out
}

/** A details sheet: each spot cropped 120x80 CSS px and shown at 300%, labelled by kind and element. */
async function detailSheets(browser: Browser) {
  const dir = join(OUT, 'sheets', 'details')
  mkdirSync(dir, { recursive: true })
  const page = await browser.newPage({ viewport: { width: 1600, height: 800 }, deviceScaleFactor: 2 })
  const made: string[] = []
  for (const s of SHOTS) {
    for (const size of SIZES) {
      const name = `${s.id}-${size.name}`
      const json = join(OUT, `${name}.details.json`)
      if (!existsSync(json) || !existsSync(join(OUT, `${name}.png`))) continue
      const spots = JSON.parse(readFileSync(json, 'utf8')) as Spot[]
      if (!spots.length) continue
      const Z = 3
      const CW = 120
      const CH = 80
      const src = pathToFileURL(join(OUT, `${name}.png`)).href
      const tile = (p: Spot) => {
        const left = Math.max(0, Math.min(size.width - CW, p.x - CW / 2))
        const top = Math.max(0, Math.min(size.height - CH, p.y - CH / 2))
        return `<figure><figcaption>${p.kind}<small>${p.what.replace(/</g, '&lt;')}</small></figcaption>
          <div class="c" style="background-image:url('${src}');background-size:${size.width * Z}px ${size.height * Z}px;background-position:-${left * Z}px -${top * Z}px"></div></figure>`
      }
      const html = `<!doctype html><meta charset="utf-8"><style>
        body{margin:0;background:#e9e9e9;font:600 16px/1.25 -apple-system,system-ui,sans-serif;color:#111}
        .g{display:grid;grid-template-columns:repeat(4,${CW * Z}px);gap:14px;padding:16px;width:max-content}
        figure{margin:0;background:#fff;border:1px solid #bbb}
        figcaption{padding:6px 10px;border-bottom:1px solid #ddd}
        small{display:block;font-weight:500;font-size:12px;color:#444;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:${CW * Z - 20}px}
        .c{width:${CW * Z}px;height:${CH * Z}px;background-repeat:no-repeat}
        h1{margin:16px 16px 0;font-size:20px}</style>
        <h1>${name} · details at 300% · ${HASH} · ${SCALE}x</h1><div class="g">${spots.map(tile).join('')}</div>`
      const file = join(dir, `${name}.html`)
      writeFileSync(file, html)
      await page.goto(pathToFileURL(file).href)
      await page.waitForTimeout(150)
      const out = join(dir, `${name}.png`)
      await page.locator('body').screenshot({ path: out })
      rmSync(file)
      made.push(out)
    }
  }
  await page.close()
  return made
}

/* ── contact sheets ────────────────────────────────────────── */
const GROUPS = ['home', 'plan', 'lessons-board', 'cards', 'you', 'arena-notebook', 'landing-admin'] as const
async function sheets(browser: Browser) {
  const dir = join(OUT, 'sheets')
  for (const f of existsSync(dir) ? readdirSync(dir) : []) if (f.endsWith('.png')) rmSync(join(dir, f))
  mkdirSync(join(dir, 'html'), { recursive: true })
  const have = new Set(readdirSync(OUT))
  const page = await browser.newPage({ viewport: { width: 2440, height: 800 }, deviceScaleFactor: 1 })
  const made: string[] = []
  for (const group of GROUPS) {
    for (const size of SIZES) {
      const tiles = SHOTS.filter((s) => s.group === group && have.has(`${s.id}-${size.name}.png`)).map((s) => s.id)
      for (let n = 0; n * 6 < tiles.length; n++) {
        const part = tiles.slice(n * 6, n * 6 + 6)
        const w = 1200
        const cols = 2
        const html = `<!doctype html><meta charset="utf-8"><style>
          body{margin:0;background:#e9e9e9;font:600 22px/1.2 -apple-system,system-ui,sans-serif;color:#111}
          .g{display:grid;grid-template-columns:repeat(${cols},${w}px);gap:20px;padding:20px;width:max-content}
          figure{margin:0;background:#fff;border:1px solid #bbb}
          figcaption{padding:10px 12px;border-bottom:1px solid #ddd}
          img{display:block;width:${w}px;height:auto}
          h1{margin:20px 20px 0;font-size:26px}</style>
          <h1>${group} · ${size.name} · ${HASH}${tiles.length > 6 ? ` · ${n + 1}` : ''}</h1>
          <div class="g">${part.map((id) => `<figure><figcaption>${id}</figcaption><img src="${pathToFileURL(join(OUT, `${id}-${size.name}.png`)).href}"></figure>`).join('')}</div>`
        const file = join(dir, 'html', `${group}-${size.name}-${n + 1}.html`)
        writeFileSync(file, html)
        await page.goto(pathToFileURL(file).href)
        await page.waitForFunction(() => [...document.images].every((i) => i.complete))
        const out = join(dir, `${group}-${size.name}-${n + 1}.png`)
        await page.locator('body').screenshot({ path: out })
        made.push(out)
      }
    }
  }
  rmSync(join(dir, 'html'), { recursive: true, force: true })
  await page.close()
  return made
}

/* ── main ──────────────────────────────────────────────────── */
async function main() {
  mkdirSync(OUT, { recursive: true })
  const todo = SHOTS.filter((s) => ONLY.test(s.id))
  for (const shot of todo) {
    for (const size of SIZES) {
      const name = `${shot.id}-${size.name}`
      for (const suffix of ['.png', '-full.png', '.details.json']) rmSync(join(OUT, name + suffix), { force: true })
    }
  }
  const stopServer = await serve()
  let browser: Browser | undefined
  const failed: string[] = []
  try {
    browser = await chromium.launch({ channel: 'chrome' })
    const chrome = browser
    const jobs = SIZES.flatMap((size) => todo.map((s) => () => capture(chrome, s, size, failed)))
    const lanes = Array.from({ length: 3 }, async () => {
      for (let job = jobs.shift(); job; job = jobs.shift()) await job()
    })
    await Promise.all(lanes)
    const made = await sheets(browser)
    made.push(...(await detailSheets(browser)))
    /* failed.txt keeps earlier misses for screens this run didn't retry. */
    const kept = existsSync(join(OUT, 'failed.txt')) ? readFileSync(join(OUT, 'failed.txt'), 'utf8').split('\n').filter((l) => l && !todo.some((s) => SIZES.some((size) => l.startsWith(`${s.id}-${size.name}:`)))) : []
    failed.push(...kept)
    failed.sort()
    writeFileSync(join(OUT, 'failed.txt'), failed.join('\n') + (failed.length ? '\n' : ''))
    const all = SHOTS.length * SIZES.length
    const count = SHOTS.filter((shot) => existsSync(join(OUT, `${shot.id}-desktop.png`))).length
    console.log(`\n${HASH}: ${count} of ${all} captured in ${OUT}; ${made.length} sheets`)
    if (failed.length) console.log(`Not captured:\n  ${failed.join('\n  ')}`)
  } finally {
    await browser?.close()
    stopServer()
  }
}
/* Run only when called as a script; a11y.ts imports the screen list. */
if (resolve(process.argv[1] ?? '') === import.meta.filename)
  main().catch((e) => {
    console.error(e)
    process.exit(1)
  })
