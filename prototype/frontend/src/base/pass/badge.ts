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
  /** Plux's one line about them, printed as a quote. */
  intro?: string
  /** What they're into, at most three, printed as plain words. */
  tags?: string[]
  /** What they say they can teach: an amber ring while claimed, filled once proven. */
  teach?: { topic: string; proven: boolean; label?: string; art?: string }
  /** Where they're heading, already in display words. */
  heading?: string
  /** "2026–27 · odd sem" */
  term?: string
  /** Proof-days kept this week, of the target; drawn as a strip. */
  days?: { kept: number; target: number }
}

/** A skill's art for the seal, loaded once; the card draws it only after it has loaded (preloadArt). */
const ARTS = new Map<string, HTMLImageElement>()
export function preloadArt(src: string): Promise<void> {
  if (typeof Image === 'undefined') return Promise.resolve()
  const had = ARTS.get(src)
  if (had?.complete) return Promise.resolve()
  return new Promise((done) => {
    const img = had ?? new Image()
    img.onload = () => done()
    img.onerror = () => (ARTS.delete(src), done())
    if (!had) { img.src = src; ARTS.set(src, img) }
  })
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
  /* The brand face (base.css): Allo for every printed word. No hand-lettering on the pass (lead, 5 Dec). */
  head: 'Allo, system-ui, sans-serif',
  ui: 'Allo, system-ui, sans-serif'
}

/** Canvas text needs the faces loaded first, or the first paint uses a fallback and never repaints. */
export async function fontsReady() {
  if (typeof document === 'undefined' || !document.fonts) return
  await Promise.all([
    document.fonts.load(`700 64px ${F.head}`),
    document.fonts.load(`600 24px ${F.ui}`),
    document.fonts.load(`800 40px ${F.head}`)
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

/** Initials for the monogram: the first letter of up to two words. */
const initialsOf = (name: string) =>
  name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]!.toUpperCase()).join('')

/** A small chip: a rounded tile with its words, `filled` for what they're into, outlined for facts. Returns its width. */
function chip(x: CanvasRenderingContext2D, l: number, mid: number, text: string, filled: boolean) {
  x.font = `600 22px ${F.ui}`
  const w = x.measureText(text).width + 34
  rounded(x, l, mid - 22, w, 44, 22)
  if (filled) {
    x.fillStyle = 'rgba(244,241,236,0.09)'
    x.fill()
  } else {
    x.strokeStyle = 'rgba(244,241,236,0.16)'
    x.lineWidth = 1.5
    x.stroke()
  }
  x.fillStyle = filled ? 'rgba(244,241,236,0.9)' : MUTE
  x.textBaseline = 'middle'
  x.fillText(text, l + 17, mid + 1)
  x.textBaseline = 'alphabetic'
  return w
}

/** Chips in a row from `l`, stopping before the edge; empty, three ghost chips hold the place. */
function chips(x: CanvasRenderingContext2D, l: number, mid: number, words: string[] | undefined, filled: boolean, ghost: number[]) {
  if (!words?.length) {
    for (const w of ghost) {
      x.fillStyle = GHOST
      rounded(x, l, mid - 22, w, 44, 22)
      x.fill()
      l += w + 10
    }
    return
  }
  for (const t of words) {
    x.font = `600 22px ${F.ui}`
    if (l + x.measureText(t).width + 34 > W - 44) break
    l += chip(x, l, mid, t, filled) + 10
  }
}

/** The teach seal: a ring of ticks in amber while claimed; a filled amber seal with a check once proven. */
function seal(x: CanvasRenderingContext2D, cx: number, cy: number, r: number, state: 'none' | 'claimed' | 'proven') {
  if (state === 'none') {
    x.beginPath()
    x.arc(cx, cy, r, 0, Math.PI * 2)
    x.fillStyle = GHOST
    x.fill()
    return
  }
  /* the seal's toothed edge: short ticks round the rim */
  x.strokeStyle = AMBER
  x.lineCap = 'round'
  x.lineWidth = 3
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2
    x.beginPath()
    x.moveTo(cx + Math.cos(a) * (r - 4), cy + Math.sin(a) * (r - 4))
    x.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r)
    x.stroke()
  }
  x.beginPath()
  x.arc(cx, cy, r - 10, 0, Math.PI * 2)
  if (state === 'proven') {
    x.fillStyle = AMBER
    x.fill()
    x.strokeStyle = GROUND
    x.lineWidth = 4.5
    x.lineJoin = 'round'
    x.beginPath()
    x.moveTo(cx - 10, cy + 1)
    x.lineTo(cx - 3, cy + 8)
    x.lineTo(cx + 11, cy - 8)
    x.stroke()
  } else {
    x.strokeStyle = AMBER
    x.lineWidth = 2.5
    x.stroke()
    /* claimed: an open dot in the middle, waiting for the check */
    x.beginPath()
    x.arc(cx, cy, 5, 0, Math.PI * 2)
    x.fillStyle = AMBER
    x.fill()
  }
  x.lineCap = 'butt'
}

/** A small flag: where they're heading. */
function flag(x: CanvasRenderingContext2D, l: number, base: number) {
  x.strokeStyle = AMBER
  x.lineWidth = 2.5
  x.lineCap = 'round'
  x.beginPath()
  x.moveTo(l, base)
  x.lineTo(l, base - 18)
  x.stroke()
  x.fillStyle = AMBER
  x.beginPath()
  x.moveTo(l + 1, base - 18)
  x.lineTo(l + 13, base - 14)
  x.lineTo(l + 1, base - 10)
  x.closePath()
  x.fill()
  x.lineCap = 'butt'
}

/** `chalk`: the colour their points earned (economy.ts CHALK), as #rrggbb, for the monogram. Default white (tier 0). */
export function front(f: CardFace, chalk = PAPER) {
  const [c, x] = canvas(W, H)
  x.fillStyle = GROUND
  x.fillRect(0, 0, W, H)
  glow(x, 0.3)
  slot(x)

  /* the head: the braced mark, and the term as a quiet outlined tag */
  mark(x, 44, 78, 40)
  x.textBaseline = 'alphabetic'
  if (f.term) {
    x.font = `600 17px ${F.ui}`
    const tw = x.measureText(f.term).width + 28
    rounded(x, W - 44 - tw, 80, tw, 34, 17)
    x.strokeStyle = 'rgba(244,241,236,0.14)'
    x.lineWidth = 1.5
    x.stroke()
    x.fillStyle = MUTE
    x.textBaseline = 'middle'
    x.fillText(f.term, W - 44 - tw + 14, 98)
    x.textBaseline = 'alphabetic'
  }

  /* who: a monogram in their chalk, then the name, big */
  const mx = 44 + 50
  const my = 288
  x.beginPath()
  x.arc(mx, my, 50, 0, Math.PI * 2)
  if (f.name) {
    const g = x.createLinearGradient(mx, my - 50, mx, my + 50)
    g.addColorStop(0, chalk)
    g.addColorStop(1, shade(chalk, 0.72))
    x.fillStyle = g
    x.fill()
    x.fillStyle = GROUND
    x.font = `800 40px ${F.head}`
    x.textAlign = 'center'
    x.textBaseline = 'middle'
    x.fillText(initialsOf(f.name), mx, my + 2)
    x.textAlign = 'left'
    x.textBaseline = 'alphabetic'
  } else {
    x.fillStyle = GHOST
    x.fill()
  }

  let y = 498
  const nx = mx + 50 + 28
  if (f.name) {
    x.fillStyle = PAPER
    let size = 76
    x.font = `800 ${size}px ${F.head}`
    while (x.measureText(f.name).width > W - 44 - nx && size > 36) x.font = `800 ${(size -= 4)}px ${F.head}`
    x.textBaseline = 'middle'
    x.fillText(f.name, nx, my + 4)
    x.textBaseline = 'alphabetic'
  } else bar(x, nx, my - 27, 300, 54)

  /* the degree, as outlined facts */
  chips(x, 44, 418, f.line?.split(/\s*·\s*/).filter(Boolean), false, [130, 110])

  /* Plux's line: a quote, in the app's own type */
  y = 498
  x.fillStyle = AMBER
  x.font = `800 72px ${F.head}`
  x.fillText('“', 40, y + 34)
  if (f.intro) {
    x.fillStyle = 'rgba(244,241,236,0.92)'
    x.font = `600 27px ${F.ui}`
    let ly = y + 22
    for (const l of wrap(x, f.intro, W - 88 - 44, 2)) {
      x.fillText(l, 88, ly)
      ly += 37
    }
  } else {
    bar(x, 88, y + 2, W - 176, 22)
    bar(x, 88, y + 38, W - 260, 22)
  }

  /* what they're into: filled chips */
  chips(x, 44, 618, f.tags, true, [112, 96, 84])

  /* can teach: the seal, the topic beside it */
  const sy = 712
  const art = f.teach?.art ? ARTS.get(f.teach.art) : undefined
  if (art?.complete && art.naturalWidth) {
    /* the skill's own art in the seal, its ring of ticks round it */
    x.save()
    x.beginPath()
    x.arc(44 + 36, sy, 30, 0, Math.PI * 2)
    x.clip()
    const k = Math.max(60 / art.naturalWidth, 60 / art.naturalHeight)
    x.drawImage(art, 44 + 36 - (art.naturalWidth * k) / 2, sy - (art.naturalHeight * k) / 2, art.naturalWidth * k, art.naturalHeight * k)
    x.restore()
    x.strokeStyle = AMBER
    x.lineWidth = 2.5
    x.beginPath()
    x.arc(44 + 36, sy, 33, 0, Math.PI * 2)
    x.stroke()
  } else seal(x, 44 + 36, sy, 36, f.teach ? (f.teach.proven ? 'proven' : 'claimed') : 'none')
  if (f.teach) {
    x.fillStyle = MUTE
    x.font = `600 17px ${F.ui}`
    x.fillText(f.teach.label ?? (f.teach.proven ? 'Proven · can teach' : 'Can teach'), 134, sy - 8)
    x.fillStyle = PAPER
    let size = 30
    x.font = `700 ${size}px ${F.head}`
    while (x.measureText(f.teach.topic).width > W - 178 && size > 18) x.font = `700 ${(size -= 2)}px ${F.head}`
    x.fillText(f.teach.topic, 134, sy + 26)
  } else {
    bar(x, 134, sy - 24, 110, 16)
    bar(x, 134, sy + 2, 200, 24)
  }

  /* footer: where they're heading, and the week's proof-days as a meter */
  x.strokeStyle = 'rgba(244,241,236,0.1)'
  x.lineWidth = 2
  x.beginPath()
  x.moveTo(44, 786)
  x.lineTo(W - 44, 786)
  x.stroke()
  flag(x, 46, 826)
  x.fillStyle = MUTE
  x.font = `600 16px ${F.ui}`
  x.fillText('Heading for', 66, 824)
  if (f.heading) {
    x.fillStyle = PAPER
    x.font = `700 26px ${F.head}`
    x.fillText(wrap(x, f.heading, 300, 1)[0]!, 44, 860)
  } else bar(x, 44, 838, 220, 24)

  const target = f.days?.target ?? 5
  const kept = f.days?.kept ?? 0
  const seg = 22
  const gap = 6
  const right = W - 44
  const left = right - 7 * seg - 6 * gap
  x.textAlign = 'right'
  x.fillStyle = PAPER
  x.font = `700 20px ${F.ui}`
  const count = `${kept}/${target}`
  x.fillText(count, right, 825)
  const cw = x.measureText(count).width
  x.fillStyle = MUTE
  x.font = `600 16px ${F.ui}`
  x.fillText('Proof-days', right - cw - 10, 824)
  x.textAlign = 'left'
  for (let i = 0; i < 7; i++) {
    const l = left + i * (seg + gap)
    rounded(x, l, 842, seg, 14, 4)
    if (i < kept) {
      x.fillStyle = '#8fd3a6'
      x.fill()
    } else if (i < target) {
      x.strokeStyle = 'rgba(216,162,94,0.8)'
      x.lineWidth = 2
      x.stroke()
    } else {
      x.fillStyle = 'rgba(244,241,236,0.07)'
      x.fill()
    }
  }

  grain(x, W, H, 0.035)
  return c.toDataURL('image/png')
}

/** A hex colour darkened by `k` (0..1), for the monogram's fall-off. */
function shade(hex: string, k: number) {
  const n = parseInt(hex.slice(1), 16)
  const ch = (v: number) => Math.round(v * k).toString(16).padStart(2, '0')
  return `#${ch((n >> 16) & 255)}${ch((n >> 8) & 255)}${ch(n & 255)}`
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
