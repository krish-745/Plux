/**
 * A card pack you tear open. Ported from the team's own card-pack demo (NOTICE.md), without its mascot and with one
 * card inside: the pack flies in, follows the pointer, and tears along a ragged line under the hand (or all at once
 * on a press). The strip curls off in slices showing the foil's silver inside, a fan of warm ribbons pours out of the
 * tear, confetti is blown out of the mouth, the pack drops away and the card is fired up out of it.
 *
 * The motion is the demo's own: SwiftUI-style springs stepped at 240 Hz, the tear's springs and jolts, the ribbons'
 * travelling waves, the confetti's drag. It runs outside React on the shared holo clock; `Pack.tsx` mounts it.
 *
 * The tear redraws `clip-path` and the ribbons redraw an SVG while they move (about a second), and the confetti is
 * one canvas. That is the one place the holo code paints instead of moving layers: a tear cannot be a transform.
 */
import { Spring, clamp, onTick, pose, stepAll } from './spring'
import { TEAR, Y_MAX, band, deepest, makeTear, mirror, poly, steer, yAt, type Jag } from './tear'
import { sfx } from './sfx'

export interface PackOpts {
  /** the stage the pack is built in */
  root: HTMLElement
  /** where the confetti goes: a box over everything; each piece is its own element, moved by transform only */
  fx: HTMLElement
  /** the confetti's colours (the card's own); the foil's warm bands without them */
  colors?: string[]
  /** the demo's fan of ribbons pouring out of the tear. Off by default: it redraws SVG paths every frame. The torn
   * strip itself is the ribbon that slides off. */
  fan?: boolean
  /** printed big on the front */
  mark: string
  /** printed small, top right */
  series: string
  /** the card's drawing, as SVG markup, pressed into the middle of the front */
  emboss?: string
  /** a fixed colourway (the design system's tiered packs) instead of the next warm one, and a class on the pack for its styling */
  skin?: string
  look?: string
  /** printed small, bottom right (default "1 card") */
  count?: string
  reduce: boolean
  /** torn open: the card leaves from `slot`, fired up at `kick` px/s, and is inside the pack below `mouth()` */
  onOpen: (slot: HTMLElement, out: { kick: number; mouth: () => number }) => void
  /** announced to a screen reader once the pack is open */
  say: (text: string) => void
}

/** Funda's warm colourways for the foil pouch: never the same twice in a row */
const SKINS: [string, string][] = [
  ['Amber', '#c9752a'],
  ['Clay', '#b4553d'],
  ['Moss', '#4f7446'],
  ['Plum', '#6e4562'],
  ['Night', '#2a2620']
]
/** the ribbons and the confetti, in the foil's warm colours instead of a rainbow */
const BANDS = ['#f2a65a', '#e9a8a0', '#f9e27a', '#b9d68a', '#e89a3c', '#d98b6a', '#f6d2a2']
const NR = 35
/** 36 bits of confetti, each gone 0.9 s after it leaves the pack. The pack never tears itself: the student tears it. */
const BITS = 36
const LIFE = 0.9
/** dragged past this share of the way across, the tear finishes on its own */
const DONE_AT = 0.6
const CY = 107.5
const SPAN = 1500
const TIP = 36
const ORBIT_OUT = 1.6

const rand = (a: number, b: number) => a + Math.random() * (b - a)
const tint = (hex: string, k: number) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * (1 - k) + 255 * k).toString(16).padStart(2, '0')).join('')
const ribbon = (a: string[], b: string[]) => `M${a.join('L')}L${b.slice().reverse().join('L')}Z`
const svg = (s: string) => `url("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100' preserveAspectRatio='none'>${s}</svg>")`
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls: string, html = '') => {
  const e = document.createElement(tag)
  e.className = cls
  e.innerHTML = html
  return e
}

/** light and shade, drawn fresh for every pack in % of the pouch: streaks of shine under the top seal, crumples above the bottom one */
function light(st: CSSStyleDeclaration) {
  const f = (n: number) => n.toFixed(2)
  let lit = ''
  let dark = 'M0 93.2V91.6'
  for (let x = 0; x < 100; ) {
    const w = rand(0.5, 2.6)
    lit += `<rect x='${f(x)}' y='6.8' width='${f(w)}' height='${f(rand(3.2, 8.5))}' fill='url(%23g)' fill-opacity='${f(rand(0.08, 0.42))}'/>`
    x += w + rand(0, 1.4)
  }
  for (let x = 0; x < 100; ) {
    const w = rand(2.5, 7)
    const peak = x + w * rand(0.35, 0.65)
    x = Math.min(100, x + w)
    dark += `Q${f(peak)} ${f(rand(86.6, 90))} ${f(x)} ${f(rand(91.1, 91.7))}`
  }
  st.setProperty('--shine', svg(`<linearGradient id='g' x2='0' y2='1'><stop stop-color='%23fff' stop-opacity='.7'/><stop offset='1' stop-color='%23fff' stop-opacity='0'/></linearGradient><filter id='b'><feGaussianBlur stdDeviation='.28 .5'/></filter><g filter='url(%23b)'>${lit}</g>`))
  st.setProperty('--shade', svg(`<filter id='b'><feGaussianBlur stdDeviation='.35 .24'/></filter><path d='${dark}V93.2Z' fill-opacity='.1' filter='url(%23b)'/>`))
}

let lastSkin = -1

export function mountPack(o: PackOpts) {
  const { root, fx, reduce } = o
  const fan = !!o.fan
  const handheld = matchMedia('(pointer: coarse)').matches
  const K = handheld ? 8 : 12
  const STEP = handheld ? 3.5 : 2.5
  const esc = (s: string) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)

  /* ── the pack ── */
  const ground = el('i', 'pk-ground')
  const scene = el('div', 'pk-scene')
  const flow = el('div', 'pk-flow')
  flow.setAttribute('aria-hidden', 'true')
  const rays = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  rays.setAttribute('class', 'pk-rays')
  rays.setAttribute('viewBox', '0 0 100 76')
  flow.append(rays)
  if (!o.fan) flow.style.display = 'none'
  const pack = el('div', 'pk-pack')
  const front = el('div', 'pk-skin pk-front', `<span class="pk-tag">Tear here ⟶</span><span class="pk-lips"><i class="pk-lip"></i></span><span class="pk-series">${esc(o.series)}</span><b class="pk-mark">${esc(o.mark)}</b>${o.emboss ? `<span class="pk-emboss" aria-hidden="true">${o.emboss}</span>` : ''}<span class="pk-foot pk-l">plux</span><span class="pk-foot pk-r">${esc(o.count ?? '1 card')}</span>`)
  const back = el('div', 'pk-skin pk-back', '<i class="pk-fin"></i><b class="pk-mark pk-sm">plux</b><p class="pk-blurb">One card, earned</p>')
  front.setAttribute('aria-hidden', 'true')
  back.setAttribute('aria-hidden', 'true')
  const flap = el('div', 'pk-flap')
  flap.setAttribute('aria-hidden', 'true')
  /* where the card waits inside, just under the deepest a tear can go */
  const slot = el('i', 'pk-slot')
  const hit = el('button', 'pk-hit')
  hit.type = 'button'
  hit.setAttribute('aria-label', reduce ? 'A card pack. Press to open it.' : 'A card pack. Drag across the top to tear it open, or press Enter.')
  pack.append(front, back, flap, slot, hit)
  scene.append(flow, pack)
  root.append(ground, scene)
  const body = [front, back]
  const bodyLip = front.querySelector<HTMLElement>('.pk-lip')!

  /* rounded, bulging sides: strips stacked through the pouch's depth, each pushed out a little further toward the
     middle of the depth and standing shorter the further back it sits, so the edge rolls away from the face */
  const rims: { el: HTMLElement; s: number; top: number }[] = []
  for (const s of [-1, 1])
    for (const deg of [80, 60, 40, 20, 0, -20, -40, -60, -80]) {
      const a = (deg * Math.PI) / 180
      const behind = (1 - Math.sin(a)) / 2
      const off = 4
      const b = 5 * Math.cos(a)
      const r = el('i', 'pk-rim')
      const edge = Array.from({ length: 13 }, (_, i): [number, number] => [((off + b * Math.sin((Math.PI * i) / 12) ** 0.8) / (off + b)) * 100, (i / 12) * 100])
      const shape: [number, number][] = [[0, 0], ...edge, [0, 100]]
      const tone = s > 0 ? `#000 ${(10 + behind * 40).toFixed(0)}%` : `#fff ${(45 * (1 - behind)).toFixed(0)}%`
      const top = 11.5 + behind * 13
      r.style.cssText =
        `${s > 0 ? 'left' : 'right'}:calc(50% + var(--pw)*.476 - ${off}px);width:${(off + b).toFixed(2)}px;top:${top.toFixed(2)}%;bottom:${top.toFixed(2)}%;` +
        `transform:translateZ(calc(var(--d)*${(Math.sin(a) / 2).toFixed(3)}));clip-path:${poly(s > 0 ? shape : mirror(shape))};background:color-mix(in srgb,var(--pack),${tone})`
      pack.insertBefore(r, flap)
      rims.push({ el: r, s, top })
    }

  /* the tear strip: slices along its length, each bent a little further than the last so the loose end curls toward
     you and shows the silver inside of the foil */
  const plies = Array.from({ length: K }, () => {
    const p = el('div', 'pk-ply', '<div class="pk-skin pk-front"><span class="pk-tag">Tear here ⟶</span><i class="pk-lip"></i><i class="pk-tone"></i></div><div class="pk-skin pk-foil"><i class="pk-tone"></i></div>')
    p.hidden = true
    flap.append(p)
    const [pf, pb] = [...p.children] as HTMLElement[]
    return { el: p, front: pf!, foil: pb!, lip: pf!.querySelector<HTMLElement>('.pk-lip')!, shade: pf!.querySelector<HTMLElement>('.pk-tone')!, under: pb!.querySelector<HTMLElement>('.pk-tone')!, done: false }
  })

  /* ── state ── */
  let skin = (lastSkin + 1 + ((Math.random() * (SKINS.length - 1)) | 0)) % SKINS.length
  lastSkin = skin
  pack.style.setProperty('--pack', o.skin ?? SKINS[skin]![1])
  if (o.look) pack.classList.add(...o.look.split(' '))
  light(pack.style)
  const { jag, roll } = makeTear(rand)
  const P = pose({ x: 0, y: 0, rx: 0, ry: 0, rz: 0 }, 0.7, 0.28)
  const tear = { p: new Spring(0, 0.1), th: new Spring(0, 0.28, 0.35), ph: new Spring(0, 0.3, 0.2), dir: 1 as 1 | -1, last: 0 }
  /* the clench while it is torn, and the flow showing */
  const squeeze = new Spring(0, 0.3, 0.45)
  const glow = new Spring(0, 0.5)
  let anchor = { y: 0, rz: 0, rx: 0, ry: 0, sq: 0 }
  const pointer = { x: innerWidth / 2, y: innerHeight / 2, in: false }
  let state: 'enter' | 'idle' | 'open' = 'enter'
  let drag: { id: number; x0: number; y0: number; p0: number; moved: boolean; dy?: number; k?: number } | null = null
  let wasDrag = false
  let fall: { y: number; v: number } | null = null
  let fly: { x: number; y: number; vx: number; vy: number; th: number; vth: number; ph: number; vph: number } | null = null
  let t = 0
  let openedAt = 0
  let nudgeAt = 5
  let PW = 0
  let PH = 0
  let gone = false

  /* ── confetti: a short burst of paper in still air, each piece an element moved by transform and faded by opacity ── */
  const fill = o.colors?.length ? o.colors : [...BANDS, '#fff8ec']
  type Bit = { el?: HTMLElement; kind: number; fill: string; age?: number; inside?: boolean; lx: number; ly: number; lz: number; up: number; a: number; sp: number; r: number; r0: number; spin: number; c: number; slip: number; glide: number; sc: number; ph: number; x: number; y: number; z: number; vx: number; vy: number; vz: number }
  let bits: Bit[] = reduce ? [] : Array.from({ length: BITS }, (_, i) => ({ kind: i % 3, fill: fill[i % fill.length]!, lx: 0, ly: 0, lz: 0, up: 0, a: 0, sp: 0, r: 0, r0: 0, spin: 0, c: 0, slip: 0, glide: 0, sc: 1, ph: 0, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0 }))

  const measure = () => {
    PW = pack.offsetWidth
    PH = pack.offsetHeight
  }

  /* ── ribbons: a fan pours out of the whole torn part of the opening, the colours repeating across it. Each edge
     is a wave travelling out along it, so the fan flows; each ribbon leaves the opening hot and fades as it goes ── */
  type Line = { ox: number; x: number; ux: number; uy: number; ph: number; r: number }
  type Rib = { mx: number; gx: number; r: number; L: number; c: string; on: boolean; len: number; g: Spring }
  let lines: Line[] = []
  let ribbons: Rib[] = []
  let motes: { el: SVGCircleElement; j: number; u: number; v: number; sp: number; r: number }[] = []
  let bandEls: SVGPathElement[] = []
  let edgeEls: SVGPathElement[] = []
  let stops: SVGStopElement[] = []
  let reach = 0
  let drained = false
  let Y0 = 62.5
  let R0 = 45
  function sprout() {
    const k0 = rand(0, 7) | 0
    const u = PW / 100
    Y0 = 62.5 + (((Y_MAX - TEAR) / 100) * PH) / u
    R0 = CY - Y0
    lines = Array.from({ length: NR + 1 }, (_, j) => {
      const ox = 3 + (94 * j) / NR
      const x = 50 + ((ox - 50) * R0) / 45
      const a = Math.atan2(x - 50, R0) + rand(-0.012, 0.012)
      return { ox, x, ux: Math.sin(a), uy: -Math.cos(a), ph: j * 0.35 + rand(-0.1, 0.1), r: Math.hypot(x - 50, R0) }
    })
    ribbons = Array.from({ length: NR }, (_, j) => {
      const r = (lines[j]!.r + lines[j + 1]!.r) / 2
      return { mx: (lines[j]!.ox + lines[j + 1]!.ox) / 2, gx: (lines[j]!.x + lines[j + 1]!.x) / 2, r, L: 0, c: BANDS[(j + k0) % 7]!, on: false, len: 0, g: new Spring(0, 0.4, reduce ? 0 : 0.3) }
    })
    const hot = 26 + Y0 - 62.5
    rays.innerHTML = `<defs><radialGradient id="pk-mote"><stop offset=".2" stop-color="#fff"/><stop offset=".45" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
      ${ribbons
        .map((b, j) => {
          const ux = (lines[j]!.ux + lines[j + 1]!.ux) / 2
          const uy = (lines[j]!.uy + lines[j + 1]!.uy) / 2
          return `<linearGradient id="pk-b${j}" gradientUnits="userSpaceOnUse" x1="${b.gx.toFixed(2)}" y1="${Y0}" x2="${(b.gx + ux * hot).toFixed(2)}" y2="${(Y0 + uy * hot).toFixed(2)}"><stop stop-color="${tint(b.c, 0.7)}"/><stop offset="1" stop-color="${b.c}"/></linearGradient>`
        })
        .join('')}
      <radialGradient id="pk-fade-g" gradientUnits="userSpaceOnUse" cx="50" cy="${Y0 + R0}" r="${SPAN}"><stop stop-color="#fff" stop-opacity="0"/><stop stop-color="#fff"/><stop stop-color="#fff"/><stop stop-color="#fff" stop-opacity="0"/></radialGradient>
      <mask id="pk-fade" maskUnits="userSpaceOnUse"><rect fill="url(#pk-fade-g)"/></mask>
      <filter id="pk-bloom" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="2.4"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
      <g${handheld ? '' : ' filter="url(#pk-bloom)"'}><g${handheld ? '' : ' mask="url(#pk-fade)"'}>${ribbons.map((_, j) => `<path class="pk-band" fill="url(#pk-b${j})"/>`).join('')}
      ${handheld ? '' : `<g fill="none" stroke="#fff" stroke-opacity=".7" stroke-width=".4">${'<path class="pk-edge"/>'.repeat(NR + 1)}</g>`}${'<circle class="pk-mote" fill="url(#pk-mote)"/>'.repeat(10)}</g></g>`
    bandEls = [...rays.querySelectorAll<SVGPathElement>('.pk-band')]
    edgeEls = [...rays.querySelectorAll<SVGPathElement>('.pk-edge')]
    stops = [...rays.querySelectorAll<SVGStopElement>('#pk-fade-g stop')]
    motes = [...rays.querySelectorAll<SVGCircleElement>('.pk-mote')].map((m) => ({ el: m, j: -1, u: Math.random(), v: rand(0.2, 0.8), sp: rand(0.3, 0.5), r: rand(1.6, 3) }))
    fit()
  }
  /* all that depends on the size of the window, so a turned phone still has the fan reaching the top */
  function fit() {
    const u = PW / 100
    const room = 2.5 + (innerHeight / 2 - PH * (0.5 - TEAR / 100)) / u
    const w = Math.min(innerWidth / 2 / u, room * 1.2 + 60) + 20
    reach = reduce ? 45 + room * 0.6 : (45 + room) * Math.hypot(47 / 45, 1) + TIP + 20
    for (const b of ribbons) b.L = reach - b.r
    const box = { x: 50 - w, y: 32.5 - room, width: 2 * w, height: room + 60 }
    for (const e of rays.querySelectorAll('#pk-fade,#pk-fade rect,#pk-bloom')) for (const k in box) e.setAttribute(k, box[k as keyof typeof box].toFixed(1))
  }
  function pour(dt: number) {
    const ft = reduce ? 0 : t
    const xt = tear.dir > 0 ? tear.p.x * 100 : 100 - tear.p.x * 100
    const sway = Math.sin(ft * 0.9) * 1.5
    const go = !reduce && state === 'open'
    const s = t - openedAt
    const u = PW / 100
    const a = (anchor.rz * Math.PI) / 180
    const roof = 60 + ((-innerHeight / 2 - anchor.y) / Math.cos(a) + PH * (0.5 - TEAR / 100)) / u
    const full = ((Y0 + R0 - roof) * ribbons[0]!.r) / R0 + TIP + 20
    /* thrown: the front leaves the opening fast and slows as it goes out past the top, and the tail follows it */
    const far = go ? reach + (full - reach) * (1 - (1 - Math.min(1, s / 0.5)) ** 2) : reach
    const tail = R0 - 5 + (go ? (full + 21 - R0) * clamp((s - 0.35) / 0.55, 0, 1) ** 2 : 0)
    const carry = go ? (45 * s * s) / (s + 0.25) : 0
    for (const b of ribbons) {
      if (state === 'idle' && tear.p.x > 0 && (tear.dir > 0 ? b.mx < xt : b.mx > xt)) b.on = true
      b.g.to = b.on ? 1 : 0
      b.len = b.L * Math.max(0, b.g.x) + far - reach
    }
    if (!handheld) [tail - 16, tail, far - TIP, far].forEach((v, i) => stops[i]?.setAttribute('offset', clamp(Math.min(v, far) / SPAN, 0, 1).toFixed(4)))
    /* a point d along edge j: out along its direction, pushed sideways by a wave that grows as it goes */
    const at = (j: number, d: number): [number, number] => {
      const e = lines[j]!
      const k = Math.min(1, d / 90)
      const w = (0.4 + 2 * k) * Math.sin(((d - carry) / 22 - ft * 1.4) * 2 * Math.PI + e.ph) + sway * k
      return [e.x + e.ux * d - e.uy * w, Y0 + e.uy * d + e.ux * w]
    }
    const lead = handheld ? 0 : 20
    const side = innerWidth / 2 / u + 14
    const fix = (v: number) => Math.round(v * 20) / 20
    const edges = lines.map((e, j) => {
      const stop = Math.min((Y0 - roof) / -e.uy, (side - Math.abs(e.x - 50)) / Math.abs(e.ux)) + 24
      const len = Math.min(Math.max(ribbons[j - 1]?.len || 0, ribbons[j]?.len || 0), stop)
      const i0 = Math.max(0, Math.floor((tail - lead - e.r) / STEP))
      const pts: string[] = []
      if (len > i0 * STEP)
        for (let i = i0; ; i++) {
          const d = Math.min(i * STEP, len)
          const [x, y] = at(j, d)
          pts.push(`${fix(x)} ${fix(y)}`)
          if (d >= len) break
        }
      return { i0, pts }
    })
    const upto = (e: { i0: number; pts: string[] }, len: number) => e.pts.slice(0, Math.max(0, Math.ceil(len / STEP) - e.i0 + 1))
    ribbons.forEach((b, j) => {
      const A = upto(edges[j]!, b.len)
      const B = upto(edges[j + 1]!, b.len)
      bandEls[j]!.setAttribute('d', A.length > 1 && B.length > 1 ? ribbon(A, B) : '')
    })
    edgeEls.forEach((e, j) => e.setAttribute('d', edges[j]!.pts.length > 1 ? `M${edges[j]!.pts.join('L')}` : ''))
    drained = go && s > 0.9
    const out = ribbons.flatMap((b, j) => (b.on ? [j] : []))
    for (const m of motes) {
      if (!reduce) m.u += dt * m.sp
      if (m.u > 1 || !ribbons[m.j]?.on) {
        if (m.u > 1) m.u -= 1
        if (!out.length) {
          m.el.setAttribute('opacity', '0')
          continue
        }
        m.j = out[rand(0, out.length) | 0]!
      }
      const len = ribbons[m.j]!.len
      const d0 = Math.max(0, tail - lines[m.j]!.r)
      const d = d0 + m.u * (len - d0)
      const [x1, y1] = at(m.j, d)
      const [x2, y2] = at(m.j + 1, d)
      m.el.setAttribute('cx', (x1 + (x2 - x1) * m.v).toFixed(2))
      m.el.setAttribute('cy', (y1 + (y2 - y1) * m.v).toFixed(2))
      m.el.setAttribute('r', (m.r * (0.6 + m.u * 0.7)).toFixed(2))
      m.el.setAttribute('opacity', (Math.sin(Math.PI * m.u) * Math.min(1, len / 20)).toFixed(2))
    }
  }

  /* ── tearing ── */
  function clips(p: number) {
    const d = tear.dir
    const xt = d > 0 ? p * 100 : 100 - p * 100
    const yt = yAt(jag, xt)
    const tip: Jag = [xt, yt, 0, 0, 0, 0]
    const torn = jag.filter(([x]) => (d > 0 ? x < xt : x > xt))
    const rest: [number, number][] = d > 0 ? [[xt, 0], [100, 0], [100, 100], [0, 100], ...torn.map((q): [number, number] => [q[0], q[1]]), [xt, yt]] : [[0, 0], [xt, 0], [xt, yt], ...torn.map((q): [number, number] => [q[0], q[1]]), [100, 100], [0, 100]]
    body[0]!.style.clipPath = poly(rest)
    body[1]!.style.clipPath = poly(mirror(rest))
    bodyLip.style.clipPath = poly(band(d > 0 ? [...torn, tip] : [tip, ...torn], 1))
    /* the rounded side is torn away with it */
    for (const r of rims) {
      const side = r.s > 0 ? 100 : 0
      if (d > 0 ? side <= xt : side >= xt) r.el.style.top = Math.max(r.top, yAt(jag, side) + 1.4).toFixed(2) + '%'
    }
    /* the loose end hinges on the tip of the tear */
    flap.style.transformOrigin = `${xt}% ${yt}%`
    const w = 100 / K
    const lap = 0.25
    plies.forEach((s, k) => {
      const lo = d > 0 ? k * w : Math.max(k * w, xt)
      const hi = d > 0 ? Math.min((k + 1) * w, xt) : (k + 1) * w
      if (hi <= lo) {
        s.el.hidden = true
        return
      }
      s.el.hidden = false
      if (s.done) return
      const L = d < 0 && lo === xt ? lo : Math.max(0, lo - lap)
      const R = d > 0 && hi === xt ? hi : Math.min(100, hi + lap)
      const span: Jag[] = [[L, yAt(jag, L), 0, 0, 0.8, 0], ...jag.filter((q) => q[0] > L && q[0] < R), [R, yAt(jag, R), 0, 0, 0.8, 0]]
      const piece: [number, number][] = [[L, 0], [R, 0], ...span.slice().reverse().map((q): [number, number] => [q[0], q[1]])]
      s.front.style.clipPath = poly(piece)
      s.foil.style.clipPath = poly(mirror(piece))
      s.lip.style.clipPath = poly(band(span, -1))
      s.done = d > 0 ? hi < xt || xt >= 100 : lo > xt || xt <= 0
    })
    /* going out from the tip each hinge bends further than the last, and the longer the strip the tighter it rolls */
    const k0 = clamp(Math.floor((d > 0 ? xt - 1e-6 : xt) / w), 0, K - 1)
    const bend = (2.6 + 2.6 * p) * roll
    const jit = Math.min(1, Math.abs(tear.p.v) * 0.4) * 1.6
    let m = ''
    let sum = 0
    for (let n = 0, k = k0; k >= 0 && k < K; n++, k -= d) {
      const x = (((n ? (d > 0 ? k + 1 : k) * w : xt) / 100) * PW).toFixed(2)
      const a = d * (bend * (0.4 + 0.3 * n) + Math.sin(t * 16 + n * 0.9) * jit)
      const s = plies[k]!
      sum += a
      m += `translateX(${x}px) rotateY(${a.toFixed(2)}deg) rotateZ(${((d * 0.9 * n) / 4).toFixed(2)}deg) translateX(-${x}px) `
      s.el.style.transform = m
      s.shade.style.opacity = Math.min(0.5, Math.abs(sum) / 200).toFixed(2)
      s.under.style.opacity = Math.max(0, 0.34 - Math.abs(sum) / 420).toFixed(2)
    }
  }
  function start() {
    /* the tear would cut through "Tear here": the label fades as it starts */
    root.classList.add('pk-ripping')
    flap.classList.add('on')
    pack.classList.remove('tug')
    pack.classList.add('held')
  }
  function finishTear(response: number) {
    tear.p.set(response)
    tear.p.to = 1
    tear.th.to = rand(14, 30)
    tear.ph.to = -rand(20, 44)
  }

  const down = (e: PointerEvent) => {
    if (e.button || drag) return
    /* grabbed out of the air: it stops flying and it's yours */
    if (state === 'enter') {
      state = 'idle'
      squeeze.v -= 6
      for (const s of Object.values(P)) s.set(0.28, 0.25)
    }
    if (state !== 'idle') return
    hit.setPointerCapture(e.pointerId)
    sfx()?.grab()
    drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, p0: tear.p.to, moved: false }
  }
  const move = (e: PointerEvent) => {
    if (!drag || e.pointerId !== drag.id || state !== 'idle') return
    if (e.pointerType === 'mouse' && !e.buttons) return letGo(e)
    const dx = e.clientX - drag.x0
    let dy = e.clientY - drag.y0
    if (!drag.moved) {
      if (Math.hypot(dx, dy) < 6) return
      drag.moved = true
      tear.p.set(0.1)
      pack.classList.add('tug')
    }
    /* nothing tears until the hand really goes sideways, and only then is the side chosen */
    if (tear.p.to === 0) {
      drag.dy = dy
      if (Math.abs(dx) < 8 || Math.abs(dx) < Math.abs(dy) * 0.5) return
      tear.dir = dx < 0 ? -1 : 1
      drag.y0 = e.clientY
      dy = 0
    }
    start()
    /* a tear only moves forward, but a strip already started follows the hand whichever way it pulls */
    tear.p.to = clamp(drag.p0 + (drag.p0 ? Math.abs(dx) : dx * tear.dir) / (PW * 0.85), tear.p.to, 1)
    tear.th.to = 6 + tear.p.to * 14 + clamp(-dy * 0.16, -6, 22)
    tear.ph.to = -(8 + tear.p.to * 22) - clamp(-dy * 0.2, 0, 24)
    drag.k = (drag.k || 0) + ((clamp(dy / Math.max(60, Math.abs(dx)), -0.7, 0.7) * PW) / PH - (drag.k || 0)) * 0.3
    steer(jag, tear.p.x, tear.dir, drag.k)
    /* past 60% the rest rips on its own */
    if (tear.p.to >= DONE_AT) {
      if (hit.hasPointerCapture(drag.id)) hit.releasePointerCapture(drag.id)
      wasDrag = true
      drag = null
      finishTear(0.18)
    }
  }
  const letGo = (e: PointerEvent | Event) => {
    if (!drag || ('pointerId' in e && e.pointerId !== undefined && e.pointerId !== drag.id)) return
    wasDrag = drag.moved
    drag = null
    if (!wasDrag || state !== 'idle') return
    if (tear.p.to >= DONE_AT) return finishTear(0.18)
    sfx()?.boing()
    /* the flap relaxes and stays half torn */
    pack.classList.remove('held', 'tug')
    tear.th.to = 3 + tear.p.to * 10
    tear.ph.to = -tear.p.to * 14
  }
  const click = (e: MouseEvent) => {
    if (wasDrag && e.detail) return (wasDrag = false)
    if (state === 'enter') state = 'idle'
    if (state !== 'idle') return
    /* A pointer tears it only by dragging across the top: a plain press just jiggles it. Enter or Space (a click with
       no detail) plays the tear, the keyboard's way to do it. With reduced motion a press or a key opens it. */
    if (e.detail && !reduce) {
      sfx()?.boing()
      P.rz.v += (Math.random() < 0.5 ? -1 : 1) * 90
      squeeze.v -= 4
      return
    }
    if (!tear.p.to) tear.dir = Math.random() < 0.5 ? -1 : 1
    start()
    finishTear(tear.p.to ? 0.18 : 0.55)
    if (reduce) open()
  }
  const track = (e: PointerEvent) => {
    pointer.x = e.clientX
    pointer.y = e.clientY
    pointer.in = true
  }
  const resize = () => {
    if (!innerWidth || !innerHeight) return
    measure()
    fit()
    if (state === 'idle' && tear.p.x > 0) clips(Math.min(1, tear.p.x))
  }
  hit.addEventListener('pointerdown', down)
  hit.addEventListener('pointermove', move)
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) hit.addEventListener(type, letGo)
  hit.addEventListener('click', click)
  addEventListener('pointermove', track)
  addEventListener('resize', resize)

  /* where the card comes out, in screen px: the deepest point of the tear, riding with the pack as it drops */
  const mouth = () => innerHeight / 2 + P.y.x + (fall ? fall.y : 0) + PH * (deepest(jag) / 100 - 0.5)

  function open() {
    if (drag && hit.hasPointerCapture(drag.id)) hit.releasePointerCapture(drag.id)
    state = 'open'
    openedAt = t
    drag = null
    tear.p.x = tear.p.to = 1
    clips(1)
    hit.disabled = true
    P.rx.set(0.3)
    P.ry.set(0.3)
    P.rx.to = P.ry.to = 0
    if (reduce) {
      pack.style.visibility = flow.style.visibility = 'hidden'
      flap.className = 'pk-flap'
    } else {
      fly = { x: 0, y: 0, vx: tear.dir * 240, vy: -1900, th: tear.th.x, vth: 520, ph: tear.ph.x, vph: -320 }
      /* recoil */
      P.y.v += 320
      P.rz.v -= tear.dir * 40
      burst()
    }
    sfx()?.rip(0)
    sfx()?.pop(!reduce)
    o.say(`${o.mark} pack opened.`)
    o.onOpen(slot, { kick: (-rand(1250, 1450) * PH) / 420, mouth })
  }

  /* the confetti starts down inside the pouch and is blown up and out through the opening; most of it is slow and
     floaty once out: c is how fast that piece can fall through the air */
  function burst() {
    bits.forEach((b, i) => {
      const lx = rand(6, 94)
      const vt = 260 + 400 * Math.random() ** 1.5
      Object.assign(b, { inside: true, lx, ly: yAt(jag, lx) + rand(1, 16), lz: rand(4.6, 7), up: rand(900, 2600), a: ((lx - 50) / 50 + rand(-0.5, 0.5)) * clamp(innerWidth / 1000, 0.5, 1), sp: rand(500, 2700), r: rand(0, 360), spin: rand(-700, 700), c: 2600 / vt / vt, slip: rand(900, 2600), glide: Math.sign(lx - 50) * rand(-200, 900), sc: rand(0.9, 1.9), ph: rand(0, 6.28), age: i < 50 ? 0 : -rand(0, 0.22), x: 0, y: 0, z: 0 })
    })
  }
  /** a point in the pack, in % of the pouch across and down and px through it, to where it is on the stage */
  function onStage(lx: number, ly: number, lz: number): [number, number, number] {
    const R = Math.PI / 180
    const cx = Math.cos(P.rx.x * R)
    const sx = Math.sin(P.rx.x * R)
    const cy = Math.cos(P.ry.x * R)
    const sy = Math.sin(P.ry.x * R)
    const cz = Math.cos(P.rz.x * R)
    const sz = Math.sin(P.rz.x * R)
    const x0 = ((lx - 50) / 100) * PW
    const y0 = ((ly - 50) / 100) * PH
    const x1 = x0 * cz - y0 * sz
    const y1 = x0 * sz + y0 * cz
    const x2 = x1 * cy + lz * sy
    const z2 = -x1 * sy + lz * cy
    return [x2 + P.x.x, y1 * cx - z2 * sx + P.y.x + (fall ? fall.y : 0), y1 * sx + z2 * cx]
  }

  /* ── frame ── */
  function frame(dt: number) {
    if (gone) return
    t += dt
    const motion = reduce ? 0 : 1
    const held = pack.classList.contains('held')
    /* pulled up or down instead of across, it stretches after the hand and boings back when let go */
    const tug = motion && drag?.moved && !tear.p.to ? Math.sign(drag.dy ?? 0) * 170 * (1 - 1 / (1 + Math.abs(drag.dy ?? 0) / 170)) : 0
    squeeze.to = tug ? -Math.abs(tug) / 90 : held && state === 'idle' ? motion : 0

    if (state === 'enter' || state === 'idle') {
      const tilt = (drag?.moved ? 0.25 : 1) * (reduce ? 0.5 : 1)
      const nx = pointer.in ? clamp((pointer.x / innerWidth) * 2 - 1, -1, 1) : 0
      const ny = pointer.in ? clamp((pointer.y / innerHeight) * 2 - 1, -1, 1) : 0
      P.y.to = Math.sin(t * 1.4) * 7 * motion + tug
      /* turns to face the pointer; curls its top in while it is held */
      P.ry.to = nx * 22 * tilt
      P.rx.to = -ny * 16 * tilt - squeeze.x * 6
      P.rz.to = Math.sin(t * 0.9) * 1.6 * motion - (held && tear.p.x > 0 ? tear.dir * tear.p.x * 3 : 0)
      /* left alone it gives a little wiggle, and a half torn one flicks its strip at you */
      if (state === 'idle' && !drag && tear.p.to < 1 && motion && t > nudgeAt) {
        P.rz.v += (Math.random() < 0.5 ? -1 : 1) * 70
        if (tear.p.to) tear.th.v += 120
        nudgeAt = t + rand(4, 7)
      }
    }
    stepAll([...Object.values(P), tear.p, tear.th, tear.ph, squeeze, glow, ...ribbons.map((b) => b.g)], dt)

    if (state === 'idle' && tear.p.x > 0) {
      const p = Math.min(1, tear.p.x)
      const dp = p - tear.last
      tear.last = p
      sfx()?.rip(dp > 0 ? (dp / Math.max(dt, 0.004) / 4) ** 0.6 : 0)
      /* each bit of tear jolts the pack and spurts the flow */
      if (dp > 0 && motion) {
        P.rz.v += rand(-1, 1) * Math.min(dp, 0.02) * 900
        P.y.v += dp * 420
        tear.th.v += dp * 300
        squeeze.v += dp * 20
        for (const b of ribbons) if (b.on) b.g.v += dp * 6
      }
      if (dp > 0 || Math.abs(tear.p.v) > 0.001) clips(p)
      /* let go of, the loose strip flaps in the draft coming out of the tear */
      const draft = drag ? 0 : motion * (Math.sin(t * 5.3) + Math.sin(t * 8.7) * 0.5)
      flap.style.transform = `rotateZ(${(tear.th.x + draft) * tear.dir}deg) rotateX(${tear.ph.x + draft * 1.5}deg)`
      if (p > 0.985 && tear.p.to >= 1) open()
    }
    /* flows while it is torn, then goes up past the top of the screen, until the last of it has gone */
    glow.to = (state === 'idle' && tear.p.x > 0) || (state === 'open' && !reduce && !drained) ? 1 : 0
    if (fan && (glow.x > 0.003 || glow.to)) {
      rays.style.opacity = glow.x.toFixed(3)
      pour(dt)
    }
    if (fly) {
      fly.vy += 2600 * dt
      fly.x += fly.vx * dt
      fly.y += fly.vy * dt
      fly.th += fly.vth * dt
      fly.ph += fly.vph * dt
      flap.style.transform = `translate3d(${fly.x}px,${fly.y}px,0) rotateZ(${fly.th * tear.dir}deg) rotateX(${fly.ph}deg)`
      if (t - openedAt > ORBIT_OUT) {
        fly = null
        flap.className = 'pk-flap'
      }
    }
    /* the card kicks the pack down as it leaves */
    if (state === 'open' && !fall && !reduce && t - openedAt > 0.02) fall = { y: 0, v: (1500 * PH) / 420 }
    if (fall && fall.y < innerHeight) {
      fall.v += 2800 * dt
      fall.y += fall.v * dt
      P.rz.to = tear.dir * 9
    }

    if (pack.style.visibility !== 'hidden') {
      const fy = fall ? fall.y : 0
      pack.style.transform = `translate3d(${P.x.x}px,${P.y.x + fy}px,0) rotateX(${P.rx.x}deg) rotateY(${P.ry.x}deg) rotateZ(${P.rz.x}deg) scale3d(${1 + 0.03 * squeeze.x},${1 - 0.06 * squeeze.x},1)`
      if (!fall) {
        /* the light is from the upper left: turning away pushes the glint round the left edge and dims it */
        const ps = pack.style
        ps.setProperty('--gx', clamp(-P.ry.x * 0.12, -1.5, 3).toFixed(2))
        ps.setProperty('--gl', clamp(0.8 - P.ry.x * 0.012, 0.45, 1).toFixed(2))
        ps.setProperty('--gm', clamp(50 + P.ry.x * 1.2, 20, 80).toFixed(1))
        ps.setProperty('--gt', clamp(0.85 + P.rx.x * 0.015, 0.5, 1).toFixed(2))
      }
      if (fy > innerHeight) pack.style.visibility = 'hidden'
    }
    /* the jet rides with the pack until the pack drops; then it stands straight up */
    if (!fall) {
      anchor = { y: P.y.x, rz: P.rz.x, rx: P.rx.x, ry: P.ry.x, sq: squeeze.x }
      flow.style.transform = pack.style.transform
    } else if (Math.abs(anchor.rz) + Math.abs(anchor.rx) + Math.abs(anchor.sq) > 0.01) {
      const k = Math.exp(-dt / 0.05)
      anchor.rz *= k
      anchor.rx *= k
      anchor.ry *= k
      anchor.sq *= k
      flow.style.transform = `translate3d(${P.x.x}px,${anchor.y}px,0) rotateX(${anchor.rx}deg) rotateY(${anchor.ry}deg) rotateZ(${anchor.rz}deg) scale3d(${1 + 0.03 * anchor.sq},${1 - 0.06 * anchor.sq},1)`
    }
    ground.style.transform = `translate3d(${P.x.x}px,${PH / 2 + 26}px,0) scale(${1 - P.y.x / 300})`
    ground.style.opacity = String(state === 'enter' || state === 'idle' ? clamp(1 - Math.abs(P.x.x) / 300, 0, 1) : fall ? clamp(1 - fall.y / 160, 0, 1) : 0)

    /* confetti is paper in still air: gravity pulls it as hard as it pulls the pack, drag kills the pop and sets
       how fast it can fall, and it slips from side to side as it tumbles */
    const ox = innerWidth / 2
    const oy = innerHeight * 0.4
    const R = Math.PI / 180
    bits = bits.filter((b) => {
      if (b.age === undefined || (b.age += dt) < 0) return true
      if (b.inside) {
        /* hidden by the front of the pack until it comes up past the torn edge, and only then does it fan out */
        b.ly -= ((b.up * dt) / PH) * 100
        b.r += b.spin * dt
        if (b.ly > yAt(jag, b.lx)) return true
        ;[b.x, b.y, b.z] = onStage(b.lx, b.ly, b.lz)
        b.inside = false
        b.age = 0
        b.r0 = b.r
        b.vx = Math.sin(b.a) * b.sp
        b.vy = -Math.cos(b.a) * b.sp
        b.vz = rand(0, 160)
      }
      b.z += b.vz * dt
      b.vy += 2600 * dt
      b.vx += (Math.sin(b.ph) * b.slip + b.glide) * dt
      /* a clump thrown together cuts through the air, so each piece only feels its full drag once the clump opens */
      const v = Math.hypot(b.vx, b.vy)
      const f = 1 / (1 + b.c * Math.min(1, 0.06 + b.age / 0.45) * v * dt)
      const turn = 0.35 + v / 800
      b.vx *= f
      b.vy *= f
      b.x += b.vx * dt
      b.y += b.vy * dt
      b.r += b.spin * turn * dt
      b.ph += 7 * turn * dt
      /* the burst is short: each piece fades from 0.6 s and is gone by 0.9 s */
      if (b.y >= innerHeight / 2 + 40 || b.age > LIFE) return (b.el?.remove(), false)
      const p = 1400 / (1400 - b.z)
      const k = p * b.sc
      const cr = Math.cos(b.r * R)
      const sr = Math.sin(b.r * R)
      const cq = Math.cos((b.r - b.r0) * 0.7 * R)
      if (!b.el) {
        b.el = el('i', `pk-bit k${b.kind}`)
        b.el.style.background = b.fill
        fx.append(b.el)
      }
      b.el.style.transform = `matrix(${(k * cr).toFixed(3)},${(k * sr).toFixed(3)},${(-k * sr * cq).toFixed(3)},${(k * cr * cq).toFixed(3)},${(ox + b.x * p).toFixed(1)},${(oy + (innerHeight * 0.1 + b.y) * p).toFixed(1)})`
      b.el.style.opacity = clamp((LIFE - b.age) / 0.3, 0, 1).toFixed(2)
      return true
    })
  }

  /* ── go ── */
  measure()
  sprout()
  for (const s of Object.values(P)) s.set(0.7, 0.28)
  /* flies in from the right, spinning round to its front */
  if (!reduce) {
    P.x.x = innerWidth * 0.62
    P.y.x = -50
    P.ry.x = -200
    P.rz.x = 16
    sfx()?.arrive()
  }
  const settle = setTimeout(() => state === 'enter' && (state = 'idle'), reduce ? 0 : 950)
  frame(0)
  const off = onTick(frame)

  return {
    /** tears it open from either side, as a press does */
    tear: () => hit.click(),
    /** straight to the end: it is open, the card is out, no confetti */
    skip() {
      if (state === 'open') return
      state = 'idle'
      if (!tear.dir) tear.dir = 1
      start()
      for (const b of bits) b.el?.remove()
      bits = []
      open()
    },
    hit,
    destroy() {
      gone = true
      off()
      clearTimeout(settle)
      removeEventListener('pointermove', track)
      removeEventListener('resize', resize)
      sfx()?.rip(0)
      ground.remove()
      scene.remove()
      for (const b of bits) b.el?.remove()
    }
  }
}
