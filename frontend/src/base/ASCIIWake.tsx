import { useEffect, useImperativeHandle, useRef, type Ref } from 'react'

/**
 * ASCII wake, from Bencho (MIT, bencho.dev/licence), ported from React to Vue and back to React.
 * Funda's addition is `source`: hand it a live canvas and the field takes that picture's shape,
 * frame by frame, in place of the cube. The block size is a prop for the same reason.
 */

/* ══ ASCII wake ═══════════════════════════════════════════
   A cube drawn in ink dots, the dots shrinking toward
   its edge like a halftone. The pointer drags a wake through it:
   right under the hand the characters thicken to their densest
   and stay that way while the hand rests, and
   along the path it came from they thin back out, @ to # to + to
   a dot, as the wake cools. The glyphs lean toward the hand while
   it is near. Press and a ring goes out from the press.

   ── A GRID OF NUMBERS, THEN A RAMP ──────────────────────
   Every cell holds one number. The hand adds to it along the
   line it moved,
   so a fast stroke leaves no gaps; every frame the whole grid
   cools by the same fraction. The number picks a character off
   a ramp of glyphs, lightest to densest. That is the whole
   effect — the same field-then-palette idea as the Heat map,
   with characters where the heat map has colours.

   ── THE SHIMMER ─────────────────────────────────────────
   A cell that is in the wake picks its glyph with a little
   noise, re-dealt every few frames, so the warm part of the wake
   flickers between neighbouring characters the way a terminal
   redraw does. The cold field never flickers. */

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))

/* lightest to densest; the first is always a blank */
const RAMPS: Record<string, string[]> = {
  Classic: [' ', '.', ':', '-', '=', '+', '*', '#', '%', '@'],
  Blocks: [' ', '·', '░', '▒', '▓', '█'],
  Dots: [' ', '·', '•', '●'],
  Binary: [' ', '.', ':', '0', '1']
}

/* ── the shape: a cube, seen corner on ──────────────────────
   A solid, perfectly symmetric shape: three faces of an isometric
   cube make a hexagon, lit from above so each face has its own
   strength — the top brightest, the left in half light, the right
   in shade — with a little gradient across each for depth and a
   crisp line where two faces meet. Returns the dot size directly,
   0 to 1, so the halftone is dense right to the outline.

   The dots are the ink, so which face is dense depends on the page:
   on dark the dots are light and the lit top is the dense one; on
   light they are dark, so it is printed like a halftone — the lit top
   sparse, the shaded side dense. `lit` is the dot size for a face's
   light: the same value, read the right way round for the page. */
const CUBE = 112
function cube(x: number, y: number, dark: boolean) {
  /* no face lighter than a third of a full dot: the faintest still
     reads as a face, and is still a field the wake can write on */
  const lit = (v: number) => 0.35 + 0.65 * clamp(dark ? v : 1.09 - v, 0, 1)
  const R = CUBE
  const c = Math.cos(Math.PI / 6) * R,
    h = R / 2
  /* the corners: top, upper right, bottom, lower left, upper left; the middle is 0,0 */
  const T = [0, -R] as const,
    UR = [c, -h] as const,
    B = [0, R] as const,
    LL = [-c, h] as const,
    UL = [-c, -h] as const
  /* where (x, y) sits in a face spanned from o along a and b: s, t in 0..1 when inside */
  const along = (o: readonly number[], p: readonly number[], q: readonly number[]): [number, number] => {
    const ax = p[0]! - o[0]!,
      ay = p[1]! - o[1]!,
      bx = q[0]! - o[0]!,
      by = q[1]! - o[1]!
    const dx = x - o[0]!,
      dy = y - o[1]!
    const det = ax * by - ay * bx
    return [(dx * by - dy * bx) / det, (ax * dy - ay * dx) / det]
  }
  const inside = ([s, t]: [number, number]) => s >= 0 && s <= 1 && t >= 0 && t <= 1
  /* the seams: a bright line where two faces meet, and the outline */
  const seam = (v: number) => (v < 0.045 ? 1 : 0)
  const top = along(T, UR, UL)
  if (inside(top)) {
    const [s, t] = top
    return seam(1 - s) || seam(1 - t) ? 1 : lit(0.96 - (0.1 * (s + t)) / 2)
  }
  const left = along(UL, [0, 0], LL)
  if (inside(left)) {
    const [s, t] = left
    return seam(s) ? 1 : lit(0.56 - 0.12 * t)
  }
  const right = along([0, 0], UR, B)
  if (inside(right)) {
    const [s, t] = right
    return seam(s) || seam(t) ? 1 : lit(0.13 - 0.05 * s)
  }
  return 0
}

/* the face is the system's own monospace — nothing downloaded */
const MONO = `ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace`

/* below this much heat a cell is the field: a dot */
const COLD = 0.04
/* how long a press's ring takes to spread and fade, s */
const RING_S = 2.2

type WakeProps = {
    /* the ramp of glyphs */
    glyphs?: string
    /* how big a character is, px */
    size?: number
    /* how wide the wake is, 0..100 */
    reach?: number
    /* seconds for the wake to cool */
    trail?: number
    /* how far the glyphs lean toward the hand, 0..100 */
    pull?: number
    /* the block; every distance below was tuned at 360 wide and scales with it */
    width?: number
    height?: number
    /* a live canvas to take the shape from, in place of the cube */
    source?: (() => HTMLCanvasElement | null | undefined) | undefined
    /* how much bigger than its layout size the block is drawn */
    zoom?: number
    /* Funda: how long the wake waits after the hand arrives, ms */
    lag?: number
    /* Funda: the wake's speed against the hand's. 0.5 is half speed. */
    follow?: number
    /* Funda: how long the dots take to grow in and shrink away, ms */
    fadeIn?: number
    fadeOut?: number
  }

const DEFAULTS = { glyphs: 'Classic', size: 10, reach: 50, trail: 1.2, pull: 40, width: 360, height: 240, source: undefined, zoom: 1, lag: 0, follow: 1, fadeIn: 0, fadeOut: 0 } satisfies Required<Omit<WakeProps, 'source'>> & { source: undefined }

/** The block's state and drawing, made once per mounted wake. `P` reads the current props. */
function wake(P: () => Required<Omit<WakeProps, 'source'>> & Pick<WakeProps, 'source'>) {
  const W = P().width
  const H = P().height
  const U = W / 360

  const cv = { current: null as HTMLCanvasElement | null }
  function setCanvas(el: unknown) {
    cv.current = el as HTMLCanvasElement | null
  }
  const st = {
    cols: 0,
    rows: 0,
    cw: 0,
    ch: 0,
    ox: 0,
    oy: 0,
    font: '',
    /* the wake, one number per cell */
    heat: new Float32Array(0),
    /* how far inside the shape each cell is, 0 outside to 1 */
    mask: new Float32Array(0),
    /* the hand: where it is, where it was last stamped, and how
       present it is (for the lean, which follows it out) */
    hx: -999,
    hy: -999,
    lx: NaN,
    ly: NaN,
    near: 0,
    inside: false,
    /* rings going out from presses */
    rings: [] as { x: number; y: number; t: number }[],
    deal: 0,
    tick: 0,
    raf: 0,
    ratio: 1,
    beat: 0,
    /* Funda: the hand's path, replayed by the wake on a slower clock */
    path: [] as { x: number; y: number; t: number }[],
    written: 0,
    played: 0,
    stamped: 0,
    /* Funda: how much of the field is showing, 0 to 1, and which way it's heading */
    shown: 0,
    leaving: false
  }

  /* Funda: reads the live picture into the mask. Light parts of it make full dots and its dark visor the smallest ones, so the face stays readable and the wake can still write across it. */
  let small: CanvasRenderingContext2D | null = null
  function sample() {
    const s = st
    const from = P().source?.()
    if (!from || !s.cols) return
    if (!small) {
      const c = document.createElement('canvas')
      c.width = s.cols
      c.height = s.rows
      small = c.getContext('2d', { willReadFrequently: true })
    }
    if (!small) return
    small.clearRect(0, 0, s.cols, s.rows)
    small.drawImage(from, 0, 0, s.cols, s.rows)
    const d = small.getImageData(0, 0, s.cols, s.rows).data
    for (let k = 0; k < s.mask.length; k++) {
      const a = d[k * 4 + 3]! / 255
      const l = (d[k * 4]! * 0.299 + d[k * 4 + 1]! * 0.587 + d[k * 4 + 2]! * 0.114) / 255
      s.mask[k] = a < 0.3 ? 0 : Math.max(0.05, a * clamp((l - 0.3) / 0.55, 0, 1) * 0.86)
    }
  }

  /* the grid for a character size, cut to the shape */
  function build() {
    const s = st
    const c = cv.current
    if (!c) return
    const r = Math.min(2, window.devicePixelRatio || 1) * Math.max(1, P().zoom)
    s.ratio = r
    c.width = Math.round(W * r)
    c.height = Math.round(H * r)
    /* which way round the shading reads: is the ink light (a dark page)? */
    const ink = getComputedStyle(c).color.match(/[\d.]+/g)?.map(Number) ?? [0, 0, 0]
    const dark = ink[0]! * 0.299 + ink[1]! * 0.587 + ink[2]! * 0.114 > 128
    /* rows a little tighter than the face's own leading, so the
       resting dots sit on an even grid rather than in stripes */
    s.ch = P().size * 0.82
    s.cw = P().size * 0.62
    s.cols = Math.floor(W / s.cw - 0.5)
    s.rows = Math.floor(H / s.ch)
    s.font = `500 ${P().size}px ${MONO}`
    s.heat = new Float32Array(s.cols * s.rows)
    s.mask = new Float32Array(s.cols * s.rows)
    small = null
    /* the grid centred in the block, whatever is left over split */
    const ox = (s.ox = (W - s.cols * s.cw) / 2),
      oy = (s.oy = (H - s.rows * s.ch) / 2)
    if (P().source) return sample()
    for (let j = 0; j < s.rows; j++) {
      for (let i = 0; i < s.cols; i++) {
        const x = ox + (i + 0.5 + (j & 1) * 0.5) * s.cw - W / 2,
          y = oy + (j + 0.5) * s.ch - H / 2
        s.mask[j * s.cols + i] = cube(x, y, dark)
      }
    }
  }

  /* heat dropped on the grid in a soft round at a point */
  function stamp(x: number, y: number, rad: number, amt: number) {
    const s = st
    x -= s.ox
    y -= s.oy
    const c0 = Math.max(0, Math.floor((x - rad) / s.cw))
    const c1 = Math.min(s.cols - 1, Math.ceil((x + rad) / s.cw))
    const r0 = Math.max(0, Math.floor((y - rad) / s.ch))
    const r1 = Math.min(s.rows - 1, Math.ceil((y + rad) / s.ch))
    const R2 = rad * rad
    for (let j = r0; j <= r1; j++) {
      const dy = (j + 0.5) * s.ch - y
      for (let i = c0; i <= c1; i++) {
        const dx = (i + 0.5) * s.cw - x
        const q = (dx * dx + dy * dy) / R2
        if (q >= 1) continue
        const t = 1 - q
        const k = j * s.cols + i
        s.heat[k] = Math.min(1, s.heat[k]! + amt * t * t)
      }
    }
  }

  /* the wake's width: one cell's worth at 0, a broad swathe at 100 */
  const radius = () => (12 + (clamp(P().reach, 0, 100) / 100) * 58) * U

  function paint() {
    const s = st
    const c = cv.current
    if (!c || !s.cols) return
    const g = c.getContext('2d')!
    g.setTransform(s.ratio, 0, 0, s.ratio, 0, 0)
    g.clearRect(0, 0, W, H)
    /* one ink for everything, the theme's own */
    g.fillStyle = getComputedStyle(c).color
    /* the resting dot: a real circle rather than a full stop, so
       it can be bigger than the face draws one */
    /* a halftone: the dot's AREA follows the density, up to nearly
       touching its neighbours where the shape is fullest */
    const eased = s.shown * s.shown * (3 - 2 * s.shown)
    const dot = Math.min(s.cw, s.ch) * 0.44 * eased
    g.font = s.font
    g.textAlign = 'center'
    g.textBaseline = 'middle'
    const ramp = RAMPS[P().glyphs] ?? RAMPS.Classic!
    const top = ramp.length - 1
    /* the lean: up to most of a cell toward the hand, fading with
       distance over twice the wake's width */
    const lean = (clamp(P().pull, 0, 100) / 100) * s.near
    const rad = radius()
    const far = rad * 2
    const far2 = far * far
    /* the hand's own heat, worked out fresh each frame rather than
       stored, so it never cools: a hand at rest keeps its patch */
    const R2 = rad * rad
    /* the rings, as a band that passes rather than heat that stays:
       a press leaves nothing behind it, only the wave going out */
    const rings = s.rings.map((r) => {
      /* slow and smooth: it eases out as it spreads, a soft wide band
         that fades over its whole life rather than snapping off */
      const p = r.t / RING_S
      const e = 1 - Math.pow(1 - p, 3)
      return { x: r.x, y: r.y, R: (8 + e * 260) * U, amp: 0.6 * (1 - p) * (1 - p) * Math.min(1, p * 6) }
    })
    for (let j = 0; j < s.rows; j++) {
      const y = s.oy + (j + 0.5) * s.ch
      for (let i = 0; i < s.cols; i++) {
        const k = j * s.cols + i
        const m = s.mask[k]!
        if (m <= 0) continue
        /* odd rows sit half a cell over: a halftone screen */
        const cx = s.ox + (i + 0.5 + (j & 1) * 0.5) * s.cw
        let h = s.heat[k]!
        if (s.near > 0.002) {
          const q = ((cx - s.hx) ** 2 + (y - s.hy) ** 2) / R2
          if (q < 1) h = Math.max(h, 0.95 * s.near * (1 - q) * (1 - q))
        }
        for (const r of rings) {
          /* a wide band, so the ring is a soft swell rather than a line */
          const d = (Math.hypot(cx - r.x, y - r.y) - r.R) / (24 * U)
          if (d > -2.5 && d < 2.5) h += r.amp * Math.exp(-d * d)
        }
        /* the faint faces take a little less of the wake, but only a
           little: scaled by the density outright, the lightest face
           never got warm enough to show a glyph at all */
        h *= 0.55 + 0.45 * m
        const v = Math.min(1, h)
        /* the warm part shimmers, the cold field holds still */
        let u = v * top + 0.5
        if (h > COLD) u += (hash(k, s.deal) - 0.5) * 1.6 * Math.min(1, h * 2)
        const idx = clamp(Math.floor(u), 1, top)
        let x = cx
        let yy = y
        if (lean > 0.002) {
          const dx = s.hx - x,
            dy = s.hy - yy
          const d2 = dx * dx + dy * dy
          if (d2 < far2) {
            const f = 1 - d2 / far2
            const d = Math.sqrt(d2) || 1
            /* toward the hand by a share of the gap, never past it */
            const mv = Math.min(d * 0.6, 14 * U * lean * f * f)
            x += (dx / d) * mv
            yy += (dy / d) * mv
          }
        }
        /* cold, or the lightest step: the dot, smaller toward the
           shape's edge, so the wake fades back into the field
           without a glyph popping in or out */
        if (h <= COLD || idx === 1) {
          g.globalAlpha = 1
          g.beginPath()
          g.arc(x, yy, Math.max(0.45 * eased, dot * Math.sqrt(m)), 0, Math.PI * 2)
          g.fill()
          continue
        }
        g.globalAlpha = eased
        g.fillText(ramp[idx]!, x, yy)
      }
    }
    g.globalAlpha = 1
  }

  /* the loop runs only while the wake is warm or the hand is moving */
  function run() {
    const s = st
    if (s.raf) return
    let prev = performance.now()
    const step = (t: number) => {
      const dt = Math.min(0.05, (t - prev) / 1000)
      prev = t
      replay(dt * 1000)
      const span = (s.leaving ? P().fadeOut : P().fadeIn) || 1
      s.shown = clamp(s.shown + ((s.leaving ? -1 : 1) * dt * 1000) / span, 0, 1)
      /* the cooling: the same fraction off every cell, so a trail
         of seconds T is down to a twentieth after T */
      const keep = Math.exp((-dt * 3) / Math.max(0.1, P().trail))
      let warm = 0
      for (let k = 0; k < s.heat.length; k++) {
        const h = s.heat[k]! * keep
        s.heat[k] = h < 0.003 ? 0 : h
        if (h > warm) warm = h
      }
      /* the rings run outward for RING_S and are gone */
      s.rings = s.rings.filter((r) => (r.t += dt) < RING_S)
      /* the lean follows the hand in and out */
      s.near += ((s.inside ? 1 : 0) - s.near) * (1 - Math.pow(0.004, dt))
      s.tick += dt
      if (s.tick > 0.07) {
        s.tick = 0
        s.deal++
      }
      /* Funda: a live picture keeps moving, so the mask follows it, every third frame */
      if (P().source && ++s.beat % 3 === 0) sample()
      paint()
      const still = !P().source && !s.path.length && warm === 0 && !s.rings.length && Math.abs((s.inside ? 1 : 0) - s.near) < 0.004
      s.raf = still ? 0 : requestAnimationFrame(step)
    }
    s.raf = requestAnimationFrame(step)
  }

  /* the pointer in the block's own units — the wall zooms cards */
  function where(e: PointerEvent) {
    const r = (cv.current?.parentElement ?? (e.target as HTMLElement)).getBoundingClientRect()
    const k = r.width / W
    return { x: (e.clientX - r.left) / k, y: (e.clientY - r.top) / k }
  }

  /* the hand stamps along the whole line since its last frame, a
     stamp every third of a radius, so a flick is one stroke */
  function stroke(x: number, y: number) {
    const s = st
    const rad = radius()
    if (Number.isNaN(s.lx)) {
      s.lx = x
      s.ly = y
    }
    const d = Math.hypot(x - s.lx, y - s.ly)
    const n = Math.max(1, Math.ceil(d / (rad / 3)))
    for (let k = 1; k <= n; k++) {
      const f = k / n
      stamp(s.lx + (x - s.lx) * f, s.ly + (y - s.ly) * f, rad, 0.5)
    }
    s.lx = x
    s.ly = y
    s.hx = x
    s.hy = y
    s.inside = true
  }

  /* Funda: with a lag or a slower follow, the pointer only writes down where it went, and the
     loop walks that path later. Time the hand spends resting isn't written down, so the wake
     finishes the line it was given and then waits, rather than pausing halfway along it. */
  function move(e: PointerEvent) {
    const s = st
    const { x, y } = where(e)
    if (!P().lag && P().follow >= 1) {
      stroke(x, y)
      run()
      return
    }
    const now = performance.now()
    s.written += Math.min(40, now - s.stamped)
    s.stamped = now
    if (!s.path.length) s.played = Math.max(s.played, s.written - 40)
    s.path.push({ x, y, t: s.written })
    run()
  }

  function replay(ms: number) {
    const s = st
    if (!s.path.length) return
    s.played += ms * Math.max(0.05, P().follow)
    while (s.path.length > 1 && s.path[1]!.t <= s.played) s.path.shift()
    const a = s.path[0]!
    if (s.played < a.t) return
    const b = s.path[1]
    if (b) {
      const f = (s.played - a.t) / Math.max(1, b.t - a.t)
      stroke(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f)
    } else {
      stroke(a.x, a.y)
      s.path.length = 0
    }
  }

  function enter(e: PointerEvent) {
    const s = st
    s.lx = NaN
    s.path.length = 0
    s.written = 0
    s.stamped = performance.now()
    /* the lag is real time, so it's converted to the slower clock */
    s.played = -40 - P().lag * Math.max(0.05, P().follow)
    move(e)
  }
  function leave() {
    st.inside = false
    st.lx = NaN
    st.path.length = 0
    run()
  }
  /* Funda: the block is on its way out. The dots shrink to nothing while its owner fades it. */
  function release() {
    st.leaving = true
    st.inside = false
    st.path.length = 0
    run()
  }

  function press(e: PointerEvent) {
    const { x, y } = where(e)
    st.rings.push({ x, y, t: 0 })
    run()
  }

  /* a stable 0..1 per cell per deal, so the shimmer is noise that
     holds for a few frames rather than flicker every frame */
  function hash(k: number, n: number) {
    let h = (k * 374761393 + n * 668265263) | 0
    h = Math.imul(h ^ (h >>> 13), 1274126177)
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296
  }

  /* a theme flip turns the shading round, so the field is rebuilt */
  function mount() {
    build()
    paint()
    if (P().source) run()
    const mo = new MutationObserver(() => {
      build()
      paint()
    })
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
    return () => {
      cancelAnimationFrame(st.raf)
      st.raf = 0
      mo.disconnect()
    }
  }

  return { W, H, setCanvas, mount, build, paint, enter, move, leave, press, release }
}

export interface ASCIIWakeHandle {
  release(): void
}

export default function ASCIIWake({ className, ref, ...given }: WakeProps & { className?: string; ref?: Ref<ASCIIWakeHandle | null> }) {
  const props = { ...DEFAULTS, ...Object.fromEntries(Object.entries(given).filter(([, v]) => v !== undefined)) } as Required<Omit<WakeProps, 'source'>> & Pick<WakeProps, 'source'>
  const live = useRef(props)
  live.current = props
  const w = useRef<ReturnType<typeof wake> | null>(null)
  if (!w.current) w.current = wake(() => live.current)
  const k = w.current

  useImperativeHandle(ref, () => ({ release: k.release }))
  useEffect(() => k.mount(), [k])
  const first = useRef(true)
  useEffect(() => {
    if (first.current) return
    k.build()
    k.paint()
  }, [props.size, k])
  useEffect(() => {
    if (first.current) {
      first.current = false
      return
    }
    k.paint()
  }, [props.glyphs, k])

  return (
    <div
      className={['asc', className].filter(Boolean).join(' ')}
      style={{ width: `${k.W}px`, height: `${k.H}px` }}
      role="img"
      aria-label="A field of dots that a pointer drags a wake through"
      onPointerEnter={(e) => k.enter(e.nativeEvent)}
      onPointerMove={(e) => k.move(e.nativeEvent)}
      onPointerLeave={k.leave}
      onPointerDown={(e) => k.press(e.nativeEvent)}
    >
      <canvas ref={k.setCanvas} className="asc-canvas" style={{ width: `${k.W}px`, height: `${k.H}px` }} aria-hidden="true" />
    </div>
  )
}
