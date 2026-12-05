/**
 * agentiquette's knockout: Plux has no ring of its own. The wheel's cards are cut back about GAP px from its live
 * silhouette, so where it sits on a card a sliver of the ground shows round it, and on the plain ground there is
 * nothing at all. The cut is a mask layer on .td-wheel-bob, added to the wheel's own side and bottom fades.
 *
 * Plux's outline is traced off whichever canvas is showing (the Guide's, or sphere.ts's while it turns) a few times a
 * second, then every frame pushed through the figure's real transform chain (its bounce, the turn's lean and wobble,
 * the Guide's beats). It's filled and stroked 2×GAP wide with round joins: a true dilation, so straight edges stay
 * straight, corners round off at GAP, and the vector mask is drawn anti-aliased at the screen's own resolution.
 *
 * Cheap at rest (5 Dec): the transforms of the figure and the Guide are read from computed style only while one of
 * them is animating (a beat) and a few times a second otherwise, since a read right after the frame's writes forced a
 * style pass on every frame. And while only the figure's bob moves it (the shape and its turn unchanged), the mask is
 * not rebuilt: the same picture is moved by its mask-position.
 */
export const GAP = 6
const GRID = 150
const READ_MS = 120
/** at rest (the last trace matched the one before, no beat playing) it is traced less often: each trace is a read back
    from the GPU, which stalls the frame it lands in */
const READ_REST_MS = 360
/** how often the transforms are read again while nothing is animating (a WAAPI bob sends no events) */
const REREAD_MS = 250

export interface Cut {
  fig: HTMLElement
  turn: HTMLElement
  face: HTMLElement
  size: number
  base: string | null
  outline: Float32Array[]
  readAt: number
  key: string
  /** where the figure sits in the bob, and the bob's size: measured now and then, never every frame (see `placeOf`) */
  at: { left: number; top: number; W: number; H: number; t: number } | null
  /** the computed transforms of the figure, the Guide and its inner box, as last read (see `matsOf`) */
  mats: { fig: DOMMatrix; gd: DOMMatrix; gin: DOMMatrix; figTf: string; gdEl: Element; ginEl: Element; t: number } | null
  /** CSS animations running on the Guide's boxes now (its beats): read the transforms every frame while any are */
  moving: number
  /** bumped when the traced outline really changes */
  outV: number
  /** the last trace changed nothing */
  still: boolean
  /** the shape the current mask picture was drawn for, and the translation it was drawn at */
  shape: string
  ref: { x: number; y: number }
  pos: string
}

export function makeCut(fig: HTMLElement, turn: HTMLElement, face: HTMLElement, size: number): Cut {
  const c: Cut = { fig, turn, face, size, base: null, outline: [], readAt: -1e9, key: '', at: null, mats: null, moving: 0, outV: 0, still: false, shape: '', ref: { x: 0, y: 0 }, pos: '' }
  const guide = (e: Event) => (e.target as Element | null)?.matches?.('.gd, .gd-in')
  fig.addEventListener('animationstart', (e) => guide(e) && c.moving++)
  const end = (e: Event) => {
    if (!guide(e)) return
    c.moving = Math.max(0, c.moving - 1)
    c.mats = null
  }
  fig.addEventListener('animationend', end)
  fig.addEventListener('animationcancel', end)
  return c
}

const probe = typeof document === 'undefined' ? null : document.createElement('canvas')

/* marching squares: which cell edges each corner case joins (edges 0 top, 1 right, 2 bottom, 3 left; corners tl 8,
   tr 4, br 2, bl 1). The two saddles (5, 10) are split by the cell's mean. */
const CASES: number[][] = [[], [3, 2], [2, 1], [3, 1], [0, 1], [], [0, 2], [3, 0], [3, 0], [0, 2], [], [0, 1], [3, 1], [2, 1], [3, 2], []]

/**
 * The silhouette's outlines as closed loops, traced where alpha crosses `th` and placed between samples by linear
 * interpolation, so a straight edge comes out straight. `a` is G×G alpha (0–255) at pixel centres; points are in
 * sample units, with a sample's centre at (x + 0.5, y + 0.5).
 */
export function contours(a: ArrayLike<number>, G: number, th = 128): number[][] {
  const at = (x: number, y: number) => (x < 0 || y < 0 || x >= G || y >= G ? 0 : a[y * G + x]!)
  const W2 = G + 2
  /* an edge's key: the cell corner it starts at, and whether it runs across (0) or down (1) */
  const key = (x: number, y: number, down: number) => ((y + 1) * W2 + (x + 1)) * 2 + down
  const pos = new Map<number, [number, number]>()
  const link = new Map<number, number[]>()
  const place = (k: number, x0: number, y0: number, x1: number, y1: number) => {
    if (pos.has(k)) return
    const v0 = at(x0, y0)
    const v1 = at(x1, y1)
    const t = v1 === v0 ? 0.5 : (th - v0) / (v1 - v0)
    pos.set(k, [x0 + 0.5 + (x1 - x0) * t, y0 + 0.5 + (y1 - y0) * t])
  }
  const join = (p: number, q: number) => {
    ;(link.get(p) ?? link.set(p, []).get(p)!).push(q)
    ;(link.get(q) ?? link.set(q, []).get(q)!).push(p)
  }
  for (let y = -1; y < G; y++)
    for (let x = -1; x < G; x++) {
      const tl = at(x, y), tr = at(x + 1, y), br = at(x + 1, y + 1), bl = at(x, y + 1)
      const c = (tl > th ? 8 : 0) | (tr > th ? 4 : 0) | (br > th ? 2 : 0) | (bl > th ? 1 : 0)
      if (c === 0 || c === 15) continue
      const e = [key(x, y, 0), key(x + 1, y, 1), key(x, y + 1, 0), key(x, y, 1)]
      place(e[0]!, x, y, x + 1, y)
      place(e[1]!, x + 1, y, x + 1, y + 1)
      place(e[2]!, x, y + 1, x + 1, y + 1)
      place(e[3]!, x, y, x, y + 1)
      const mid = (tl + tr + br + bl) / 4 > th
      const segs = c === 5 ? (mid ? [[3, 0], [2, 1]] : [[3, 2], [0, 1]]) : c === 10 ? (mid ? [[0, 1], [3, 2]] : [[3, 0], [2, 1]]) : [CASES[c]!]
      for (const [p, q] of segs) join(e[p!]!, e[q!]!)
    }
  const loops: number[][] = []
  const done = new Set<number>()
  for (const start of link.keys()) {
    if (done.has(start)) continue
    const loop: number[] = []
    let prev = -1
    let cur = start
    while (!done.has(cur)) {
      done.add(cur)
      const [px, py] = pos.get(cur)!
      loop.push(px, py)
      const next = link.get(cur)!.find((k) => k !== prev && !done.has(k))
      if (next === undefined) break
      prev = cur
      cur = next
    }
    if (loop.length >= 12) loops.push(loop)
  }
  return loops
}

/** Ramer–Douglas–Peucker on a closed loop: drops points within eps of the line through their neighbours. */
export function simplify(l: number[], eps: number): number[] {
  const n = l.length / 2
  if (n < 8) return l
  const keep = new Uint8Array(n)
  const stack: [number, number][] = []
  const half = n >> 1
  keep[0] = keep[half] = 1
  stack.push([0, half], [half, n])
  while (stack.length) {
    const [i, j] = stack.pop()!
    const ax = l[2 * i]!, ay = l[2 * i + 1]!
    const bx = l[2 * (j % n)]!, by = l[2 * (j % n) + 1]!
    const dx = bx - ax, dy = by - ay
    const len = Math.hypot(dx, dy) || 1
    let far = -1
    let fd = eps
    for (let k = i + 1; k < j; k++) {
      const d = Math.abs((l[2 * k]! - ax) * dy - (l[2 * k + 1]! - ay) * dx) / len
      if (d > fd) {
        fd = d
        far = k
      }
    }
    if (far < 0) continue
    keep[far] = 1
    stack.push([i, far], [far, j])
  }
  const out: number[] = []
  for (let k = 0; k < n; k++) if (keep[k]) out.push(l[2 * k]!, l[2 * k + 1]!)
  return out
}

/** The silhouette's outlines, in CSS px of the figure's box. */
function readOutline(src: HTMLCanvasElement, size: number) {
  if (!probe) return null
  probe.width = GRID
  probe.height = GRID
  const g = probe.getContext('2d', { willReadFrequently: true })!
  g.clearRect(0, 0, GRID, GRID)
  g.imageSmoothingEnabled = true
  g.imageSmoothingQuality = 'high'
  g.drawImage(src, 0, 0, GRID, GRID)
  const d = g.getImageData(0, 0, GRID, GRID).data
  const a = new Uint8ClampedArray(GRID * GRID)
  for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3]!
  const k = size / GRID
  return contours(a, GRID).map((l) => Float32Array.from(simplify(l, 0.25 / k), (v) => v * k))
}

/** two outlines the same to a twentieth of a px: a re-trace of a figure at rest changes nothing */
function sameOutline(a: Float32Array[], b: Float32Array[]) {
  if (a.length !== b.length) return false
  for (let i = 0; i < a.length; i++) {
    const x = a[i]!, y = b[i]!
    if (x.length !== y.length) return false
    for (let k = 0; k < x.length; k++) if (Math.abs(x[k]! - y[k]!) > 0.05) return false
  }
  return true
}

/** The transforms the cut follows. getComputedStyle after the frame's own writes forces a style pass, so they are read
    every frame only while a beat animates the Guide (or the figure's own transform changed), and now and then otherwise. */
function matsOf(c: Cut, gd: Element, gin: Element, now: number) {
  const figTf = c.fig.style.transform
  const m = c.mats
  if (m && !c.moving && m.gdEl === gd && m.ginEl === gin && m.figTf === figTf && now - m.t < REREAD_MS) return m
  c.mats = { fig: matrixOf(c.fig), gd: matrixOf(gd), gin: matrixOf(gin), figTf, gdEl: gd, ginEl: gin, t: now }
  return c.mats
}

const about = (m: DOMMatrix, ox: number, oy: number) => new DOMMatrix().translate(ox, oy).multiply(m).translate(-ox, -oy)
const matrixOf = (el: Element) => {
  const t = getComputedStyle(el).transform
  return !t || t === 'none' ? new DOMMatrix() : new DOMMatrix(t)
}

function project(M: DOMMatrix, o: Float32Array) {
  const out: number[] = []
  for (let i = 0; i < o.length; i += 2) {
    const p = M.transformPoint(new DOMPoint(o[i], o[i + 1], 0, 1))
    out.push(p.x / p.w, p.y / p.w)
  }
  return out
}

/** A closed subpath, always wound the same way (positive area), so overlapping pieces add up under nonzero. */
function poly(l: number[]) {
  let area = 0
  const n = l.length
  for (let i = 0; i < n; i += 2) area += l[i]! * l[(i + 3) % n]! - l[(i + 2) % n]! * l[i + 1]!
  let d = ''
  for (let k = 0; k < n; k += 2) {
    const i = area >= 0 ? k : n - 2 - k
    d += `${k ? 'L' : 'M'}${l[i]!.toFixed(2)} ${l[i + 1]!.toFixed(2)}`
  }
  return d + 'Z'
}

/** Every frame: recompute the knockout. `on` is false while Plux is hidden (before it arrives). */
export function paintCut(c: Cut, now: number, on: boolean, seen: HTMLCanvasElement | null) {
  const bob = c.fig.parentElement?.querySelector<HTMLElement>('.td-wheel-bob')
  if (!bob) return
  if (c.base === null) c.base = getComputedStyle(bob).maskImage || 'none'
  const src = c.face.querySelector<HTMLCanvasElement>('.gd-in > canvas')
  const gd = src?.parentElement?.parentElement
  if (!on || !src || !gd || !src.width) return (set(c, bob, ''), place(c, bob, 0, 0), void (c.shape = ''))
  /* while it turns its outline changes (the cap, the slight narrowing): trace it about every other frame */
  if (now - c.readAt > (seen && seen !== src ? 30 : c.still && !c.moving ? READ_REST_MS : READ_MS)) {
    c.readAt = now
    const o = readOutline(seen ?? src, c.size)
    c.still = !!o && sameOutline(o, c.outline)
    if (o && !c.still) (c.outline = o), c.outV++
  }
  const S = c.size
  const h = S / 2
  const { left, top, W, H } = placeOf(c, bob, now)
  const tn = c.turn.style.transform
  const mt = matsOf(c, gd, src.parentElement!, now)
  const M = new DOMMatrix()
    .translate(left, top)
    .multiply(about(mt.fig, h, h))
    .multiply(about(tn ? new DOMMatrix(tn) : new DOMMatrix(), h, S * 0.7))
    .multiply(about(mt.gd, h, S * 0.9))
    .multiply(about(mt.gin, h, S * 0.9))
  /* a flat transform splits into its turn and scale (the shape) and a translation: the bob only translates */
  const flat = M.m14 === 0 && M.m24 === 0 && M.m34 === 0 && M.m44 === 1
  const shape = flat ? `${c.outV}|${W}|${H}|${[M.a, M.b, M.c, M.d].map((v) => v.toFixed(4)).join(',')}` : ''
  if (flat && shape === c.shape && c.key) return place(c, bob, M.e - c.ref.x, M.f - c.ref.y)
  let d = ''
  for (const o of c.outline) d += poly(project(M, o))
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='${W}' height='${H}'><mask id='m'><rect width='${W}' height='${H}' fill='white'/><path d='${d}' fill='black' stroke='black' stroke-width='${2 * GAP}' stroke-linejoin='round'/></mask><rect width='${W}' height='${H}' mask='url(%23m)'/></svg>`
  c.shape = shape
  c.ref = { x: M.e, y: M.f }
  set(c, bob, `url("data:image/svg+xml,${svg}")`)
  place(c, bob, 0, 0)
}

/** how many layers a mask-image list has (commas outside brackets) */
const layers = (v: string) => {
  let n = 1
  let depth = 0
  for (const ch of v) {
    if (ch === '(') depth++
    else if (ch === ')') depth--
    else if (ch === ',' && depth === 0) n++
  }
  return n
}

/** move the cut's picture by (dx, dy) under the bob's own fades, which stay where they are */
function place(c: Cut, bob: HTMLElement, dx: number, dy: number) {
  const base = c.base && c.base !== 'none' ? Array(layers(c.base)).fill('0px 0px') : []
  const pos = dx || dy ? [...base, `${dx.toFixed(2)}px ${dy.toFixed(2)}px`].join(', ') : ''
  if (pos === c.pos) return
  c.pos = pos
  bob.style.maskPosition = pos
  bob.style.setProperty('-webkit-mask-position', pos)
}

/* A resize moves things: the next frame measures again. */
let resizedAt = 0
if (typeof window !== 'undefined') addEventListener('resize', () => (resizedAt = performance.now()), { passive: true })
const REMEASURE_MS = 400

/**
 * The figure's layout box (its own transform is a scale about the centre, so its centre is its layout centre) in the
 * bob's frame, and the bob's size. Reading rects every frame, right after the wheel has written its cards' transforms,
 * forced a full layout on every frame of Today (a second of every four seconds of scroll): it's measured a few times a
 * second instead, and at once after a resize. Both scroll with the page, so a scroll doesn't move one against the other.
 */
function placeOf(c: Cut, bob: HTMLElement, now: number) {
  const at = c.at
  if (at && now - at.t < REMEASURE_MS && at.t > resizedAt) return at
  const fr = c.fig.getBoundingClientRect()
  const br = bob.getBoundingClientRect()
  const h = c.size / 2
  c.at = { left: fr.left + fr.width / 2 - h - br.left, top: fr.top + fr.height / 2 - h - br.top, W: bob.offsetWidth, H: bob.offsetHeight, t: now }
  return c.at
}

function set(c: Cut, bob: HTMLElement, layer: string) {
  if (layer === c.key) return
  c.key = layer
  const base = c.base && c.base !== 'none' ? c.base : ''
  const img = [base, layer].filter(Boolean).join(', ')
  bob.style.maskImage = img
  bob.style.setProperty('-webkit-mask-image', img)
}
