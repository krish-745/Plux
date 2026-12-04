/**
 * An accessibility pass over the student screens on /mvp, at 1440x900.
 *
 *   pnpm a11y [--app <frontend dir>] [--port 5292] [--only <regex>]
 *
 * It opens the same screens as shots.ts (same moves, same blocked network) and checks four things on each:
 *   tap      an interactive element smaller than 44x44 px (inline links inside a sentence are left out)
 *   contrast text below 4.5:1 against its background (3:1 for large text: 24px, or 18.66px bold), WCAG AA
 *   colour   a state the eye can only read from colour: a state named in the element's label but not in its
 *            visible words, or same-class marks that differ only in colour and carry no words
 *   label    a control or image with no accessible name (from Chrome's own accessibility tree), or a text box
 *            named only by its placeholder
 * The prototype's own screen switcher (nav "Prototype screens") is scaffolding and is left out (decided here).
 * Output: e2e/out/a11y/<short hash>/: report.json, report.md, one outlined screenshot per screen with findings,
 * and sheets/ with the worst screens first (six tiles a sheet).
 */
import { chromium, type Browser, type Page } from '@playwright/test'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { HASH, ONLY, SHOTS, SIZES, context, serve, visit, type Shot, type Size } from './shots.mts'

const OUT = resolve(import.meta.dirname, 'out', 'a11y', HASH)

type Kind = 'tap' | 'contrast' | 'colour' | 'label'
interface Finding { kind: Kind; el: string; detail: string }
interface Screen { screen: string; size: string; findings: Finding[]; shot?: string; error?: string }

/* ── the in-page audit (tap, contrast, colour) ─────────────── */
function audit(): Finding[] {
  const out: { kind: 'tap' | 'contrast' | 'colour'; el: string; detail: string }[] = []
  const skip = (el: Element) => !!el.closest('nav[aria-label="Prototype screens"], [aria-hidden="true"], [inert]')
  const shown = (el: Element) => {
    const r = el.getBoundingClientRect()
    if (r.width < 1 || r.height < 1) return false
    const cs = getComputedStyle(el)
    if (cs.visibility === 'hidden' || cs.display === 'none') return false
    for (let a: Element | null = el; a; a = a.parentElement) if (Number(getComputedStyle(a).opacity) < 0.05) return false
    return true
  }
  const words = (el: Element) => ((el as HTMLElement).innerText ?? el.textContent ?? '').replace(/\s+/g, ' ').trim()
  const name = (el: Element) => {
    const label = el.getAttribute('aria-label') ?? el.getAttribute('title') ?? words(el)
    const cls = (el.getAttribute('class') ?? '').split(/\s+/)[0]
    return `${el.tagName.toLowerCase()}${cls ? '.' + cls : ''} "${label.slice(0, 40)}"`
  }
  const mark = (el: Element, kind: string) => el.setAttribute('data-a11y', `${el.getAttribute('data-a11y') ?? ''} ${kind}`.trim())

  /* tap targets */
  const TAP = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=tab],[role=checkbox],[role=radio],[role=switch],[role=menuitem],[role=option],[tabindex]:not([tabindex="-1"])'
  for (const el of document.querySelectorAll(TAP)) {
    if (skip(el) || !shown(el) || (el as HTMLButtonElement).disabled) continue
    /* Count the outermost control only: a button inside a link is one target. */
    if (el.parentElement?.closest(TAP)) continue
    const cs = getComputedStyle(el)
    const inSentence = el.tagName === 'A' && cs.display === 'inline' && words(el.parentElement!).length > words(el).length + 10
    if (inSentence) continue
    const r = el.getBoundingClientRect()
    if (r.width < 44 || r.height < 44) {
      out.push({ kind: 'tap', el: name(el), detail: `${Math.round(r.width)}x${Math.round(r.height)}` })
      mark(el, 'tap')
    }
  }

  /* contrast */
  const rgba = (c: string) => {
    /* color-mix() computes to color(srgb r g b / a), on a 0-1 scale. */
    const srgb = c.match(/color\(srgb ([^)]+)\)/)
    if (srgb) {
      const p = srgb[1]!.split(/[ /]+/).filter(Boolean).map(Number)
      return { r: p[0]! * 255, g: p[1]! * 255, b: p[2]! * 255, a: p[3] ?? 1 }
    }
    const m = c.match(/rgba?\(([^)]+)\)/)
    if (!m) return null
    const p = m[1]!.split(/[ ,/]+/).filter(Boolean).map(Number)
    return { r: p[0]!, g: p[1]!, b: p[2]!, a: p[3] ?? 1 }
  }
  const over = (top: { r: number; g: number; b: number; a: number }, under: { r: number; g: number; b: number }) => ({
    r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a), b: top.b * top.a + under.b * (1 - top.a)
  })
  const lum = (c: { r: number; g: number; b: number }) => {
    const f = (v: number) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b)
  }
  /** The solid colour behind an element, from its ancestors' backgrounds; null under an image, gradient or canvas. */
  const behind = (el: Element) => {
    const layers: { r: number; g: number; b: number; a: number }[] = []
    for (let a: Element | null = el; a; a = a.parentElement) {
      const cs = getComputedStyle(a)
      if (cs.backgroundImage !== 'none' || a.tagName === 'CANVAS' || a.querySelector(':scope > canvas')) return null
      const c = rgba(cs.backgroundColor)
      if (c && c.a > 0) {
        layers.push(c)
        if (c.a >= 1) break
      }
    }
    /* No opaque layer: the text sits on the page's sky or a sibling backdrop, which this can't read. */
    if (!layers.some((l) => l.a >= 1)) return null
    let base = { r: 255, g: 255, b: 255 }
    for (const l of layers.reverse()) base = over(l, base)
    return base
  }
  const seen = new Set<string>()
  for (const el of document.querySelectorAll('body *')) {
    if (skip(el) || !shown(el) || el.closest('svg, [disabled], [aria-disabled="true"]')) continue
    const own = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent ?? '').join('').trim()
    if (!own) continue
    const cs = getComputedStyle(el)
    const fg = rgba(cs.color)
    const bg = behind(el)
    if (!fg || !bg) continue
    let alpha = fg.a
    for (let a: Element | null = el; a; a = a.parentElement) alpha *= Number(getComputedStyle(a).opacity)
    const text = over({ ...fg, a: alpha }, bg)
    const [hi, lo] = [lum(text), lum(bg)].sort((x, y) => y - x) as [number, number]
    const ratio = (hi + 0.05) / (lo + 0.05)
    const px = parseFloat(cs.fontSize)
    const large = px >= 24 || (px >= 18.66 && Number(cs.fontWeight) >= 700)
    const need = large ? 3 : 4.5
    if (ratio < need) {
      const key = `${cs.color}|${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)}|${own.slice(0, 20)}`
      if (seen.has(key)) continue
      seen.add(key)
      out.push({ kind: 'contrast', el: name(el), detail: `${ratio.toFixed(2)}:1 (needs ${need}), ${Math.round(px)}px` })
      mark(el, 'contrast')
    }
  }

  /* colour alone, 1: a state in the label that the visible words don't say */
  const STATE = /\b(proven|practising|practicing|review due|due|not started|you said so|done|locked|strong|weak|medium|new|missed|overdue|ready|live|correct|wrong)\b/i
  for (const el of document.querySelectorAll('[aria-label]')) {
    if (skip(el) || !shown(el)) continue
    const m = (el.getAttribute('aria-label') ?? '').match(STATE)
    if (!m) continue
    if (new RegExp(`\\b${m[1]}\\b`, 'i').test(words(el))) continue
    if (el.querySelector('svg text, img[alt]')) continue
    out.push({ kind: 'colour', el: name(el), detail: `"${m[1]}" is in the label, not on screen` })
    mark(el, 'colour')
  }
  /* colour alone, 2: wordless marks of one class that differ only in colour */
  const groups = new Map<string, Element[]>()
  for (const el of document.querySelectorAll('body *')) {
    if (skip(el) || !shown(el) || words(el) || el.querySelector('svg,img') || el.tagName === 'svg' || el.closest('svg')) continue
    const r = el.getBoundingClientRect()
    if (r.width > 40 || r.height > 40) continue
    const cs = getComputedStyle(el)
    const colour = [cs.backgroundColor, cs.borderTopColor].find((c) => (rgba(c)?.a ?? 0) > 0 && !/^rgba?\((\d+), \1, \1/.test(c))
    if (!colour) continue
    const cls = (el.getAttribute('class') ?? '').split(/\s+/)[0]
    if (!cls) continue
    const key = `${el.parentElement?.closest('[class]')?.getAttribute('class')?.split(/\s+/)[0] ?? ''}>${cls}`
    groups.set(key, [...(groups.get(key) ?? []), el])
  }
  for (const [key, els] of groups) {
    const look = (el: Element) => {
      const cs = getComputedStyle(el)
      const r = el.getBoundingClientRect()
      return `${Math.round(r.width)}x${Math.round(r.height)}|${cs.borderRadius}|${getComputedStyle(el, '::before').content}|${getComputedStyle(el, '::after').content}`
    }
    const colours = new Set(els.map((el) => `${getComputedStyle(el).backgroundColor}|${getComputedStyle(el).borderTopColor}`))
    const shapes = new Set(els.map(look))
    const labelled = els.some((el) => el.getAttribute('aria-label') || el.getAttribute('title'))
    if (colours.size >= 2 && shapes.size === 1 && !labelled) {
      out.push({ kind: 'colour', el: key, detail: `${els.length} marks in ${colours.size} colours, same shape, no words` })
      for (const el of els) mark(el, 'colour')
    }
  }
  return out
}

/* ── missing labels, from Chrome's accessibility tree ───────── */
const NAMED = new Set(['button', 'link', 'tab', 'checkbox', 'radio', 'switch', 'menuitem', 'option', 'textbox', 'searchbox', 'combobox', 'slider', 'spinbutton', 'img', 'image'])
async function labels(page: Page): Promise<Finding[]> {
  const cdp = await page.context().newCDPSession(page)
  await cdp.send('DOM.getDocument', { depth: -1 })
  const { nodes } = (await cdp.send('Accessibility.getFullAXTree')) as { nodes: { ignored: boolean; role?: { value: string }; name?: { value: string }; backendDOMNodeId?: number }[] }
  const out: Finding[] = []
  for (const n of nodes) {
    const role = n.role?.value ?? ''
    if (n.ignored || !NAMED.has(role) || (n.name?.value ?? '').trim() || !n.backendDOMNodeId) continue
    const { object } = (await cdp.send('DOM.resolveNode', { backendNodeId: n.backendDOMNodeId }).catch(() => ({ object: {} }))) as { object: { objectId?: string } }
    if (!object.objectId) continue
    const res = (await cdp.send('Runtime.callFunctionOn', {
      objectId: object.objectId,
      returnByValue: true,
      functionDeclaration: `function () {
        if (this.closest('nav[aria-label="Prototype screens"]')) return null
        const r = this.getBoundingClientRect()
        if (r.width < 1 || r.height < 1) return null
        this.setAttribute('data-a11y', ((this.getAttribute('data-a11y') || '') + ' label').trim())
        const cls = (this.getAttribute('class') || '').split(/\\s+/)[0]
        return this.tagName.toLowerCase() + (cls ? '.' + cls : '')
      }`
    })) as { result: { value: string | null } }
    if (res.result.value) out.push({ kind: 'label', el: res.result.value, detail: `${role} with no name` })
  }
  /* A text box named only by its placeholder: the name goes when the student starts typing. */
  const placeholderOnly = await page.evaluate(() =>
    [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]), textarea')]
      .filter((el) => el.getAttribute('placeholder') && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby') && !el.getAttribute('title') && !(el as HTMLInputElement).labels?.length)
      .filter((el) => el.getBoundingClientRect().width > 0)
      .map((el) => {
        el.setAttribute('data-a11y', `${el.getAttribute('data-a11y') ?? ''} label`.trim())
        return `${el.tagName.toLowerCase()} "${el.getAttribute('placeholder')!.slice(0, 40)}"`
      })
  )
  for (const el of placeholderOnly) out.push({ kind: 'label', el, detail: 'named only by its placeholder' })
  await cdp.detach()
  return out
}

const OUTLINE = `
  [data-a11y~="label"]{outline:3px solid #d0021b!important;outline-offset:1px}
  [data-a11y~="colour"]{outline:3px dashed #7b1fa2!important;outline-offset:2px}
  [data-a11y~="contrast"]{outline:2px dotted #ef6c00!important}
  [data-a11y~="tap"]{box-shadow:0 0 0 2px #1565c0!important}`

async function check(browser: Browser, s: Shot, size: Size): Promise<Screen> {
  const ctx = await context(browser, size, !!s.firstRun)
  const page = await ctx.newPage()
  const id = `${s.id}-${size.name}`
  try {
    await visit(page, s)
    const findings = [...(await page.evaluate(audit)), ...(await labels(page))]
    let shot: string | undefined
    if (findings.length) {
      await page.addStyleTag({ content: OUTLINE })
      shot = join(OUT, `${id}.png`)
      await page.screenshot({ path: shot })
    }
    process.stdout.write('.')
    return { screen: s.id, size: size.name, findings, shot }
  } catch (e) {
    process.stdout.write('x')
    return { screen: s.id, size: size.name, findings: [], error: ((e as Error).message ?? String(e)).split('\n')[0] }
  } finally {
    await ctx.close()
  }
}

/** Worse first: a missing name or a colour-only state locks a student out; low contrast and small taps slow them. */
const WEIGHT: Record<Kind, number> = { label: 4, colour: 4, contrast: 2, tap: 1 }
const score = (r: Screen) => r.findings.reduce((n, f) => n + WEIGHT[f.kind], 0)

async function sheets(browser: Browser, worst: Screen[]) {
  const dir = join(OUT, 'sheets')
  rmSync(dir, { recursive: true, force: true })
  mkdirSync(dir, { recursive: true })
  const page = await browser.newPage({ viewport: { width: 2440, height: 800 }, deviceScaleFactor: 1 })
  const made: string[] = []
  for (const size of SIZES) {
    const tiles = worst.filter((r) => r.size === size.name && r.shot)
    for (let n = 0; n * 6 < tiles.length; n++) {
      const part = tiles.slice(n * 6, n * 6 + 6)
      const w = 1200
      const cols = 2
      const count = (r: Screen, k: Kind) => r.findings.filter((f) => f.kind === k).length
      const html = `<!doctype html><meta charset="utf-8"><style>
        body{margin:0;background:#e9e9e9;font:600 20px/1.25 -apple-system,system-ui,sans-serif;color:#111}
        .g{display:grid;grid-template-columns:repeat(${cols},${w}px);gap:20px;padding:20px;width:max-content}
        figure{margin:0;background:#fff;border:1px solid #bbb}
        figcaption{padding:10px 12px;border-bottom:1px solid #ddd}
        small{display:block;font-weight:500;font-size:15px;color:#333}
        img{display:block;width:${w}px;height:auto}
        h1{margin:20px 20px 0;font-size:24px}
        .k{margin:6px 20px 0;font:500 16px/1.3 system-ui}</style>
        <h1>a11y · ${size.name} · ${HASH} · worst first${tiles.length > 6 ? ` · ${n + 1}` : ''}</h1>
        <div class="k">Red: no name · purple dashes: state by colour alone · orange dots: contrast · blue ring: tap target under 44px</div>
        <div class="g">${part
          .map((r) => `<figure><figcaption>${r.screen}<small>label ${count(r, 'label')} · colour ${count(r, 'colour')} · contrast ${count(r, 'contrast')} · tap ${count(r, 'tap')}</small></figcaption><img src="${pathToFileURL(r.shot!).href}"></figure>`)
          .join('')}</div>`
      const file = join(dir, `${size.name}-${n + 1}.html`)
      writeFileSync(file, html)
      await page.goto(pathToFileURL(file).href)
      await page.waitForFunction(() => [...document.images].every((i) => i.complete))
      const out = join(dir, `a11y-${size.name}-${n + 1}.png`)
      await page.locator('body').screenshot({ path: out })
      rmSync(file)
      made.push(out)
    }
  }
  await page.close()
  return made
}

function markdown(results: Screen[]) {
  const lines = [`# Accessibility pass on /mvp at ${HASH}`, '', 'Worst screens first. Kinds: label, colour (state by colour alone), contrast (WCAG AA), tap (under 44x44 px).', '']
  for (const r of results) {
    if (r.error) {
      lines.push(`## ${r.screen} (${r.size}): not checked`, '', r.error, '')
      continue
    }
    if (!r.findings.length) continue
    lines.push(`## ${r.screen} (${r.size}): score ${score(r)}`, '')
    for (const k of ['label', 'colour', 'contrast', 'tap'] as Kind[]) {
      const fs = r.findings.filter((f) => f.kind === k)
      if (!fs.length) continue
      lines.push(`- **${k}** (${fs.length}): ${fs.slice(0, 8).map((f) => `${f.el} ${f.detail}`).join('; ')}${fs.length > 8 ? '; …' : ''}`)
    }
    lines.push('')
  }
  const clean = results.filter((r) => !r.error && !r.findings.length).map((r) => `${r.screen} (${r.size})`)
  if (clean.length) lines.push(`Clean: ${clean.join(', ')}`, '')
  return lines.join('\n')
}

async function main() {
  rmSync(OUT, { recursive: true, force: true })
  mkdirSync(OUT, { recursive: true })
  const stopServer = await serve()
  let browser: Browser | undefined
  try {
    browser = await chromium.launch({ channel: 'chrome' })
    const chrome = browser
    const todo = SHOTS.filter((s) => ONLY.test(s.id))
    const jobs = SIZES.flatMap((size) => todo.map((s) => () => check(chrome, s, size)))
    const results: Screen[] = []
    await Promise.all(Array.from({ length: 3 }, async () => {
      for (let job = jobs.shift(); job; job = jobs.shift()) results.push(await job())
    }))
    results.sort((a, b) => score(b) - score(a) || a.screen.localeCompare(b.screen))
    writeFileSync(join(OUT, 'report.json'), JSON.stringify(results, null, 2))
    writeFileSync(join(OUT, 'report.md'), markdown(results))
    const made = await sheets(browser, results.filter((r) => r.findings.length))
    const bad = results.filter((r) => r.findings.length).length
    console.log(`\n${HASH}: ${results.length} screens checked, ${bad} with findings, ${results.filter((r) => r.error).length} not reached; ${made.length} sheets in ${join(OUT, 'sheets')}`)
  } finally {
    await browser?.close()
    stopServer()
  }
}
main().catch((e) => {
  console.error(e)
  process.exit(1)
})
