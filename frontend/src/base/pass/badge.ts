/**
 * The lanyard's card, drawn on a canvas and handed to the Lanyard as data URLs. Every field is optional: a missing
 * one draws as a faint placeholder bar, so the card visibly fills in as the student talks. Only what the student is
 * happy to show goes here; grades and the record never do.
 */

import { MARK } from './mark'

export interface CardFace {
  name?: string
  /** "B.Tech Mechanical · year 3", under the name. */
  line?: string
  /** One line in Plux's hand. */
  intro?: string
  /** What they're into, at most three, printed as plain words. */
  tags?: string[]
  /** What they say they can teach: an amber ring while claimed, filled once proven. */
  teach?: { topic: string; proven: boolean }
  /** Where they're heading, already in display words. */
  heading?: string
  /** "2026–27 · odd sem" */
  term?: string
  /** Proof-days kept this week, of the target; drawn as a strip. */
  days?: { kept: number; target: number }
}

export const W = 640
export const H = 900

/* base.css tokens, as numbers (a canvas can't read CSS variables). */
const PAPER = '#f4f1ec'
const GROUND = '#1e1e1e'
const MUTE = 'rgba(244,241,236,0.56)'
const GHOST = 'rgba(244,241,236,0.07)'
const AMBER = '#d8a25e'

const F = {
  /* The brand face (base.css): Allo for every printed word, Virgil for Plux's hand, as on the Board. */
  head: 'Allo, system-ui, sans-serif',
  ui: 'Allo, system-ui, sans-serif',
  hand: 'Virgil, Allo, system-ui, sans-serif'
}

/** Canvas text needs the faces loaded first, or the first paint uses a fallback and never repaints. */
export async function fontsReady() {
  if (typeof document === 'undefined' || !document.fonts) return
  await Promise.all([
    document.fonts.load(`700 64px ${F.head}`),
    document.fonts.load(`500 24px ${F.ui}`),
    document.fonts.load(`500 28px ${F.hand}`)
  ]).catch(() => undefined)
}

function canvas(w: number, h: number) {
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  return [c, c.getContext('2d')!] as const
}

function rounded(x: CanvasRenderingContext2D, l: number, t: number, w: number, h: number, r: number) {
  x.beginPath()
  x.roundRect(l, t, w, h, r)
}

/** Wraps to at most `lines` lines; the last one ends in an ellipsis if it had to cut. */
function wrap(x: CanvasRenderingContext2D, text: string, max: number, lines: number) {
  const words = text.split(/\s+/)
  const out: string[] = []
  let cur = ''
  for (const w of words) {
    const next = cur ? `${cur} ${w}` : w
    if (x.measureText(next).width <= max) cur = next
    else {
      out.push(cur)
      cur = w
      if (out.length === lines) break
    }
  }
  if (out.length < lines && cur) out.push(cur)
  if (out.length === lines && words.join(' ') !== out.join(' ')) {
    let last = out[lines - 1]!
    while (last && x.measureText(`${last}…`).width > max) last = last.slice(0, -1)
    out[lines - 1] = `${last.trimEnd()}…`
  }
  return out
}

const bar = (x: CanvasRenderingContext2D, l: number, t: number, w: number, h: number) => {
  x.fillStyle = GHOST
  rounded(x, l, t, w, h, h / 2)
  x.fill()
}

/** A fine grain, so the card reads as matte stock and not as a screen. */
function grain(x: CanvasRenderingContext2D, w: number, h: number, alpha: number) {
  let s = 7
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647)
  for (let i = 0; i < (w * h) / 90; i++) {
    x.fillStyle = `rgba(244,241,236,${alpha * r()})`
    x.fillRect(r() * w, r() * h, 1.4, 1.4)
  }
}

/* The card, in the product's own look: a dark matte pane with the warm glow rising from below, the braced wordmark,
   paper type, and the goal card's dot meter for proof-days. No stamps, no rubber-stamp red. */
const glow = (x: CanvasRenderingContext2D, strength: number) => {
  const g = x.createRadialGradient(W / 2, H * 1.08, 20, W / 2, H * 1.08, H * 0.8)
  g.addColorStop(0, `rgba(216,162,94,${strength})`)
  g.addColorStop(0.5, `rgba(216,162,94,${strength * 0.25})`)
  g.addColorStop(1, 'rgba(216,162,94,0)')
  x.fillStyle = g
  x.fillRect(0, 0, W, H)
}

/** The braced {plux} wordmark, `h` px tall (brace top to brace foot), left edge at `l`, top at `t`. */
function mark(x: CanvasRenderingContext2D, l: number, t: number, h: number, ink = PAPER) {
  const k = h / 464
  x.save()
  x.translate(l - 23 * k, t + 372 * k)
  x.scale(k, k)
  for (const p of MARK) {
    x.fillStyle = p.amber ? AMBER : ink
    x.fill(new Path2D(p.d))
  }
  x.restore()
  return 1231 * k
}

const slot = (x: CanvasRenderingContext2D) => {
  x.fillStyle = 'rgba(0,0,0,0.55)'
  rounded(x, W / 2 - 54, 26, 108, 18, 9)
  x.fill()
}

export function front(f: CardFace) {
  const [c, x] = canvas(W, H)
  x.fillStyle = GROUND
  x.fillRect(0, 0, W, H)
  glow(x, 0.3)
  slot(x)

  mark(x, 44, 78, 40)
  x.textBaseline = 'alphabetic'
  x.textAlign = 'right'
  x.fillStyle = MUTE
  x.font = `600 18px ${F.ui}`
  if (f.term) x.fillText(f.term, W - 44, 108)
  x.textAlign = 'left'

  let y = 290
  if (f.name) {
    x.fillStyle = PAPER
    let size = 80
    x.font = `800 ${size}px ${F.head}`
    while (x.measureText(f.name).width > W - 88 && size > 40) x.font = `800 ${(size -= 4)}px ${F.head}`
    x.fillText(f.name, 44, y)
  } else bar(x, 44, y - 56, 300, 56)

  y += 48
  if (f.line) {
    x.fillStyle = MUTE
    x.font = `500 24px ${F.ui}`
    x.fillText(f.line, 44, y)
  } else bar(x, 44, y - 20, 240, 22)

  /* Plux's line, in its hand, as on the Board. */
  y += 70
  if (f.intro) {
    x.fillStyle = 'rgba(244,241,236,0.9)'
    x.font = `500 30px ${F.hand}`
    for (const l of wrap(x, f.intro, W - 88, 3)) {
      x.fillText(l, 44, y)
      y += 42
    }
  } else {
    bar(x, 44, y - 22, W - 130, 24)
    bar(x, 44, y + 20, W - 230, 24)
    y += 84
  }

  /* What they're into: plain words, not stamps. */
  y += 8
  if (f.tags?.length) {
    x.fillStyle = MUTE
    x.font = `600 21px ${F.ui}`
    x.fillText(wrap(x, f.tags.join('  ·  '), W - 88, 1)[0]!, 44, y)
  } else bar(x, 44, y - 18, 260, 20)

  /* Can teach: the goal card's amber ring while claimed, filled once a check proves it. */
  if (f.teach) {
    const ty = 676
    x.beginPath()
    x.arc(53, ty - 9, 9, 0, Math.PI * 2)
    if (f.teach.proven) {
      x.fillStyle = AMBER
      x.fill()
    } else {
      x.strokeStyle = AMBER
      x.lineWidth = 3
      x.stroke()
    }
    x.fillStyle = MUTE
    x.font = `600 18px ${F.ui}`
    x.fillText(f.teach.proven ? 'Proven, can teach' : 'Can teach', 74, ty - 2)
    x.fillStyle = PAPER
    let size = 30
    x.font = `700 ${size}px ${F.head}`
    while (x.measureText(f.teach.topic).width > W - 120 && size > 18) x.font = `700 ${(size -= 2)}px ${F.head}`
    x.fillText(f.teach.topic, 74, ty + 34)
  }

  /* Footer: where they're heading, and the week's proof-days as the goal card's dots. */
  x.strokeStyle = 'rgba(244,241,236,0.1)'
  x.lineWidth = 2
  x.beginPath()
  x.moveTo(44, 770)
  x.lineTo(W - 44, 770)
  x.stroke()
  x.fillStyle = MUTE
  x.font = `600 17px ${F.ui}`
  x.fillText('Heading for', 44, 808)
  if (f.heading) {
    x.fillStyle = PAPER
    x.font = `700 27px ${F.head}`
    x.fillText(wrap(x, f.heading, 330, 1)[0]!, 44, 846)
  } else bar(x, 44, 822, 220, 26)

  const target = f.days?.target ?? 5
  const kept = f.days?.kept ?? 0
  x.fillStyle = MUTE
  x.textAlign = 'right'
  x.fillText('Proof-days', W - 44, 808)
  x.textAlign = 'left'
  for (let i = 0; i < 7; i++) {
    const cx = W - 44 - (6 - i) * 26 - 9
    x.beginPath()
    x.arc(cx, 836, 9, 0, Math.PI * 2)
    if (i < kept) {
      x.fillStyle = PAPER
      x.fill()
    } else if (i < target) {
      x.strokeStyle = AMBER
      x.lineWidth = 2.5
      x.stroke()
    } else {
      x.fillStyle = 'rgba(244,241,236,0.1)'
      x.fill()
    }
  }

  grain(x, W, H, 0.035)
  return c.toDataURL('image/png')
}

/** The back: the braced mark and a line. On You it's Plux's side, with a few counts of what's behind it. */
export interface BackFace {
  /** under the mark; default "Learn it. Prove it." */
  line?: string
  /** small counts printed low on the card, e.g. ["4 proven", "14 kept"] */
  facts?: string[]
  /** a dot field printed on the back, one colour per dot, already in reading order (You: everything Plux knows) */
  dots?: string[]
  /** the big number over the field, and its words */
  count?: { n: number; words: string }
}

export function back(b: BackFace = {}) {
  const [c, x] = canvas(W, H)
  x.fillStyle = GROUND
  x.fillRect(0, 0, W, H)
  glow(x, 0.42)
  slot(x)
  if (b.dots?.length) fieldBack(x, b)
  else {
    const h = 86
    const w = 1231 * (h / 464)
    mark(x, (W - w) / 2, H / 2 - h / 2 - 20, h)
    x.fillStyle = MUTE
    x.textAlign = 'center'
    x.font = `500 22px ${F.ui}`
    x.fillText(b.line ?? 'Learn it. Prove it.', W / 2, H / 2 + 72)
  }
  if (b.facts?.length) {
    x.textAlign = 'center'
    x.font = `600 21px ${F.ui}`
    x.fillStyle = 'rgba(244,241,236,0.42)'
    x.fillText(b.facts.join('   ·   '), W / 2, H - 92)
  }
  grain(x, W, H, 0.035)
  return c.toDataURL('image/png')
}

/** The back as You draws it: a small mark, the count, and the field, row by row, each kind its own band. */
function fieldBack(x: CanvasRenderingContext2D, b: BackFace) {
  const dots = b.dots!
  mark(x, 56, 150, 40)
  x.textAlign = 'right'
  x.fillStyle = MUTE
  x.font = `500 21px ${F.ui}`
  x.fillText(b.line ?? '', W - 56, 178)
  if (b.count) {
    x.textAlign = 'left'
    x.fillStyle = PAPER
    x.font = `700 92px ${F.head}`
    x.fillText(String(b.count.n), 52, 312)
    const nw = x.measureText(String(b.count.n)).width
    x.font = `500 23px ${F.ui}`
    x.fillStyle = MUTE
    wrap(x, b.count.words, 300, 2).forEach((l, i) => x.fillText(l, 52 + nw + 18, 272 + i * 30))
  }
  /* the field: as many columns as fit, rows from there; the cell shrinks if a big record would overflow */
  const l = 56, t = 360, maxW = W - 112, maxH = 300
  let cell = 26
  const fits = (s: number) => Math.ceil(dots.length / Math.floor(maxW / s)) * s <= maxH
  while (cell > 10 && !fits(cell)) cell -= 1
  const cols = Math.floor(maxW / cell)
  const r = Math.max(3, cell * 0.34)
  dots.forEach((col, i) => {
    x.beginPath()
    x.arc(l + (i % cols) * cell + cell / 2, t + Math.floor(i / cols) * cell + cell / 2, r, 0, Math.PI * 2)
    x.fillStyle = col
    x.fill()
  })
}

/** The strap's print, read along its length: the braced wordmark, repeated. */
export function strap() {
  const [c, x] = canvas(1536, 192)
  x.fillStyle = '#161616'
  x.fillRect(0, 0, 1536, 192)
  const h = 92
  let l = 40
  while (l < 1536) l += mark(x, l, (192 - h) / 2, h, 'rgba(244,241,236,0.82)') + 90
  return c.toDataURL('image/png')
}
