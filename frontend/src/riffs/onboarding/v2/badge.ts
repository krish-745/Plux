/**
 * The lanyard's card, drawn on a canvas and handed to the Lanyard as data URLs. Every field is optional: a missing
 * one draws as a faint placeholder bar, so the card visibly fills in as the student talks. Only what the student is
 * happy to show goes here; grades and the record never do.
 */

export interface CardFace {
  name?: string
  /** "B.Tech Mechanical · year 3", under the name. */
  line?: string
  /** One line in Plux's hand. */
  intro?: string
  /** Small stamps, at most three. */
  tags?: string[]
  /** "Can teach" stamp, set by what they claim. Turns solid once proven. */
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

const PAPER = '#f4f1ec'
const INK = '#1e1e1e'
const MUTE = '#8a847c'
const GHOST = 'rgba(30,30,30,0.08)'
const STAMP = '#c2452d'
const WARM = ['#e89a3c', '#d8a25e', '#f2c27b']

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

/** Paper grain, so the card reads as stock and not as a screen. */
function grain(x: CanvasRenderingContext2D, w: number, h: number, alpha: number) {
  let s = 7
  const r = () => ((s = (s * 16807) % 2147483647) / 2147483647)
  for (let i = 0; i < (w * h) / 90; i++) {
    x.fillStyle = `rgba(30,30,30,${alpha * r()})`
    x.fillRect(r() * w, r() * h, 1.4, 1.4)
  }
}

export function front(f: CardFace) {
  const [c, x] = canvas(W, H)
  x.fillStyle = PAPER
  x.fillRect(0, 0, W, H)

  /* The warm band, the same glow that rises under every screen. */
  const band = x.createLinearGradient(0, 0, W, 190)
  band.addColorStop(0, WARM[0]!)
  band.addColorStop(0.55, WARM[1]!)
  band.addColorStop(1, WARM[2]!)
  x.fillStyle = band
  x.fillRect(0, 0, W, 190)
  /* Slot for the clip. */
  x.fillStyle = 'rgba(30,30,30,0.85)'
  rounded(x, W / 2 - 54, 26, 108, 18, 9)
  x.fill()

  x.fillStyle = INK
  x.font = `800 26px ${F.head}`
  x.textBaseline = 'alphabetic'
  x.fillText('PLUX', 40, 108)
  x.font = `600 17px ${F.ui}`
  x.textAlign = 'right'
  x.fillText('STUDENT PASS', W - 40, 104)
  x.font = `500 17px ${F.ui}`
  x.fillStyle = 'rgba(30,30,30,0.7)'
  if (f.term) x.fillText(f.term.toUpperCase(), W - 40, 130)
  x.textAlign = 'left'

  /* Monogram, half on the band. */
  const cx = 104
  const cy = 196
  x.fillStyle = PAPER
  x.beginPath()
  x.arc(cx, cy, 70, 0, Math.PI * 2)
  x.fill()
  x.fillStyle = f.name ? INK : GHOST
  x.beginPath()
  x.arc(cx, cy, 60, 0, Math.PI * 2)
  x.fill()
  if (f.name) {
    x.fillStyle = PAPER
    x.font = `800 64px ${F.head}`
    x.textAlign = 'center'
    x.fillText(f.name[0]!.toUpperCase(), cx, cy + 23)
    x.textAlign = 'left'
  }

  let y = 330
  if (f.name) {
    x.fillStyle = INK
    let size = 72
    x.font = `800 ${size}px ${F.head}`
    while (x.measureText(f.name).width > W - 80 && size > 40) x.font = `800 ${(size -= 4)}px ${F.head}`
    x.fillText(f.name, 40, y)
  } else bar(x, 40, y - 52, 300, 52)

  y += 46
  if (f.line) {
    x.fillStyle = MUTE
    x.font = `500 24px ${F.ui}`
    x.fillText(f.line, 40, y)
  } else bar(x, 40, y - 20, 240, 22)

  /* Plux's line, in its hand. */
  y += 62
  if (f.intro) {
    x.fillStyle = INK
    x.font = `500 29px ${F.hand}`
    for (const l of wrap(x, f.intro, W - 80, 3)) {
      x.fillText(l, 40, y)
      y += 40
    }
  } else {
    bar(x, 40, y - 22, W - 120, 24)
    bar(x, 40, y + 18, W - 220, 24)
    y += 80
  }

  /* Stamps. */
  y += 10
  let tx = 40
  x.font = `600 19px ${F.ui}`
  const tags = f.tags?.length ? f.tags : null
  for (const t of tags ?? ['', '']) {
    const w = t ? x.measureText(t).width + 36 : 130
    if (tx + w > W - 40) break
    if (t) {
      x.strokeStyle = INK
      x.lineWidth = 2
      rounded(x, tx, y - 6, w, 40, 20)
      x.stroke()
      x.fillStyle = INK
      x.fillText(t, tx + 18, y + 20)
    } else bar(x, tx, y - 6, w, 40)
    tx += w + 10
  }

  /* Can-teach stamp: outlined while claimed, inked once proven. */
  if (f.teach) {
    x.save()
    x.translate(W - 150, 690)
    x.rotate(-0.16)
    x.strokeStyle = STAMP
    x.fillStyle = f.teach.proven ? STAMP : 'transparent'
    x.lineWidth = 4
    rounded(x, -110, -46, 220, 92, 14)
    if (f.teach.proven) x.fill()
    x.stroke()
    x.setLineDash([2, 5])
    rounded(x, -100, -36, 200, 72, 10)
    x.stroke()
    x.setLineDash([])
    x.fillStyle = f.teach.proven ? PAPER : STAMP
    x.textAlign = 'center'
    x.font = `700 15px ${F.ui}`
    x.fillText(f.teach.proven ? 'PROVEN · CAN TEACH' : 'CAN TEACH', 0, -10)
    let size = 30
    x.font = `800 ${size}px ${F.head}`
    const topic = f.teach.topic.toUpperCase()
    while (x.measureText(topic).width > 180 && size > 16) x.font = `800 ${(size -= 2)}px ${F.head}`
    x.fillText(topic, 0, 24)
    x.restore()
    x.textAlign = 'left'
  }

  /* Footer: where they're heading, and the week's proof-days. */
  x.strokeStyle = 'rgba(30,30,30,0.14)'
  x.lineWidth = 2
  x.beginPath()
  x.moveTo(40, 770)
  x.lineTo(W - 40, 770)
  x.stroke()
  x.fillStyle = MUTE
  x.font = `600 15px ${F.ui}`
  x.fillText('HEADING FOR', 40, 806)
  if (f.heading) {
    x.fillStyle = INK
    x.font = `700 26px ${F.head}`
    x.fillText(wrap(x, f.heading, 330, 1)[0]!, 40, 842)
  } else bar(x, 40, 820, 220, 26)

  const target = f.days?.target ?? 5
  const kept = f.days?.kept ?? 0
  x.fillStyle = MUTE
  x.font = `600 15px ${F.ui}`
  x.textAlign = 'right'
  x.fillText('PROOF-DAYS', W - 40, 806)
  x.textAlign = 'left'
  for (let i = 0; i < 7; i++) {
    const l = W - 40 - (7 - i) * 26 + 4
    x.fillStyle = i < kept ? WARM[0]! : i < target ? 'rgba(30,30,30,0.16)' : 'rgba(30,30,30,0.05)'
    rounded(x, l, 822, 20, 20, 6)
    x.fill()
  }

  grain(x, W, H, 0.05)
  return c.toDataURL('image/png')
}

export function back() {
  const [c, x] = canvas(W, H)
  const g = x.createRadialGradient(W / 2, H * 1.05, 40, W / 2, H * 1.05, H * 0.95)
  g.addColorStop(0, WARM[0]!)
  g.addColorStop(0.45, '#5a3a1c')
  g.addColorStop(1, INK)
  x.fillStyle = g
  x.fillRect(0, 0, W, H)
  x.fillStyle = 'rgba(244,241,236,0.85)'
  rounded(x, W / 2 - 54, 26, 108, 18, 9)
  x.fill()
  x.fillStyle = PAPER
  x.textAlign = 'center'
  x.font = `800 44px ${F.head}`
  x.fillText('If found,', W / 2, H / 2 - 20)
  x.fillText('return to Plux.', W / 2, H / 2 + 34)
  x.font = `500 22px ${F.ui}`
  x.fillStyle = 'rgba(244,241,236,0.6)'
  x.fillText('Learn it. Prove it.', W / 2, H / 2 + 92)
  grain(x, W, H, 0.06)
  return c.toDataURL('image/png')
}

/** The strap's print, read along its length. */
export function strap() {
  const [c, x] = canvas(1536, 192)
  x.fillStyle = INK
  x.fillRect(0, 0, 1536, 192)
  x.fillStyle = WARM[0]!
  x.font = `800 64px ${F.head}`
  x.textBaseline = 'middle'
  const word = 'PLUX  ·  LEARN IT  ·  PROVE IT  ·  '
  let l = 20
  while (l < 1536) {
    x.fillText(word, l, 98)
    l += x.measureText(word).width
  }
  return c.toDataURL('image/png')
}
