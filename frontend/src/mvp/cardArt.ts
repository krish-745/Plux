/**
 * A skill card's own pattern: a mirrored pixel blot, like a Rorschach print, drawn from the skill's id so a card always
 * has the same face. Pure: no clock, no Math.random. The deck face shows it whole; the open card shows it as a band at
 * its foot, cropped by the frame, which is what ties the two faces together.
 *
 * The grid is COLS × ROWS. Only the top-left quarter is rolled; it is mirrored on both axes. Each cell is one of four
 * inks: 0 empty, 1 the card's strong hue, 2 near-black, 3 the accent (rare).
 */

export const COLS = 10
export const ROWS = 14

export type Tint = 'pis' | 'blue' | 'lav' | 'paper'
export const TINTS: Tint[] = ['pis', 'blue', 'lav', 'paper']

/** FNV-1a, enough to spread short ids */
function hash(s: string) {
  let h = 0x811c9dc5
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i)
    h = Math.imul(h, 0x01000193)
  }
  return h >>> 0
}

/** mulberry32: a small seeded generator */
function rng(seed: number) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** the card's field colour, from its id */
export const tintOf = (id: string): Tint => TINTS[hash(`tint:${id}`) % TINTS.length]!

export interface Pattern {
  /** ROWS × COLS, row-major, ink index per cell */
  cells: number[]
  tint: Tint
}

const cache = new Map<string, Pattern>()

/** the pattern for a skill id. `roll` gives the same card a different draw (the open card may stir); 0 is its face. */
export function patternOf(id: string, roll = 0): Pattern {
  const key = `${id}#${roll}`
  const hit = cache.get(key)
  if (hit) return hit
  const r = rng(hash(key))
  const hw = COLS / 2
  const hh = ROWS / 2
  /* the quarter: denser toward the centre of the whole card, so the blot holds together and leaves a margin */
  let q: number[] = []
  for (let y = 0; y < hh; y++)
    for (let x = 0; x < hw; x++) {
      const dx = (hw - 0.5 - x) / hw
      const dy = (hh - 0.5 - y) / hh
      const near = 1 - Math.min(1, Math.hypot(dx * 0.95, dy * 0.9))
      q.push(r() < 0.12 + near * 1.05 ? 1 : 0)
    }
  /* past the quarter's inner edges the mirror continues it; past the outer edges is empty */
  const at = (g: number[], x: number, y: number) => {
    const mx = x >= hw ? 2 * hw - 1 - x : x
    const my = y >= hh ? 2 * hh - 1 - y : y
    return mx < 0 || my < 0 ? 0 : g[my * hw + mx]!
  }
  const around = (g: number[], x: number, y: number) => {
    let n = 0
    for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) if (j || k) n += at(g, x + k, y + j) ? 1 : 0
    return n
  }
  /* two passes of a cave rule: lone pixels go, holes fill, so it reads as a few solid shapes rather than noise */
  for (let pass = 0; pass < 2; pass++) {
    const g = q
    q = g.map((v, i) => {
      const n = around(g, i % hw, (i / hw) | 0)
      return n >= 5 ? 1 : n <= 2 ? 0 : v
    })
  }
  /* inks: the body is the strong hue; its core (no empty cell beside it) is near-black; the accent in two mirrored spots */
  const body = q.map((v, i) => (v ? i : -1)).filter((i) => i >= 0)
  const spots = new Set([body[Math.floor(r() * body.length)], body[Math.floor(r() * body.length)]])
  q = q.map((v, i) => {
    if (!v) return 0
    if (spots.has(i)) return 3
    const x = i % hw
    const y = (i / hw) | 0
    const core = at(q, x - 1, y) && at(q, x + 1, y) && at(q, x, y - 1) && at(q, x, y + 1)
    return core ? 2 : 1
  })
  const cells: number[] = []
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) cells.push(at(q, x, y))
  const p = { cells, tint: tintOf(id) }
  cache.set(key, p)
  return p
}

/**
 * How a proof state draws the pattern, so a card you only claimed never looks earned. Shape and fill carry it, never
 * colour alone:
 *   proven     every pixel, solid
 *   practising the lower half solid, the upper half outlined
 *   fading     every third pixel gone, the rest washed out
 *   new        small dots where the pixels will be
 *   claimed    outlines only, on a dark field
 *   locked     faint dots on a dark field
 */
export type Fill = 'solid' | 'outline' | 'dot' | 'gone'
export type Stage = 'proven' | 'practising' | 'fading' | 'new' | 'claimed' | 'locked'

export function fillAt(stage: Stage, i: number): Fill {
  const y = (i / COLS) | 0
  switch (stage) {
    case 'proven':
      return 'solid'
    case 'practising':
      return y >= ROWS / 2 ? 'solid' : 'outline'
    case 'fading':
      return (i * 7 + y) % 3 === 0 ? 'gone' : 'solid'
    case 'claimed':
      return 'outline'
    case 'new':
    case 'locked':
      return 'dot'
  }
}

/** one SVG path per ink and fill, in cell units: pixels with a hairline gap so the grid shows */
export function pathsOf(p: Pattern, stage: Stage) {
  const out: Record<string, string> = {}
  const g = 0.08
  p.cells.forEach((ink, i) => {
    if (!ink) return
    const f = fillAt(stage, i)
    if (f === 'gone') return
    const x = i % COLS
    const y = (i / COLS) | 0
    const k = `${ink}-${f}`
    let d: string
    if (f === 'dot') d = `M${x + 0.36} ${y + 0.36}h0.28v0.28h-0.28z`
    else if (f === 'outline') d = `M${x + 0.18} ${y + 0.18}h0.64v0.64h-0.64z`
    else d = `M${x + g} ${y + g}h${1 - 2 * g}v${1 - 2 * g}h${-(1 - 2 * g)}z`
    out[k] = (out[k] ?? '') + d
  })
  return out
}
