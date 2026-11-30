/**
 * Handwriting that writes itself: text laid out as single pen strokes, so it can be drawn on stroke by stroke.
 *
 * The face is EMS Tech (public/fonts/EMSTech.svg, SIL OFL, see EMS-OFL.txt): a one-line version of Architects
 * Daughter, so the same letters also exist as an ordinary font (@fontsource/architects-daughter) for static text.
 * The parsing and the spacing fix follow chicken-scratch (MIT, github.com/SlightlyOffSync/chicken-scratch).
 * Pure: no DOM, no clock. Same text and seed, same strokes.
 */

export interface Glyph { adv: number; paths: number[][] }
export type Face = Record<string, Glyph>

/** Font units (1000 per em). The SVG's own advances are loose, so each glyph is re-spaced from its ink. */
const TRACK = 150
const SPACE = 330
const SLANT = 0.03
const DESCENDER = 0.7
export const LINE = 1.25

/** Marks the face lacks, drawn in its hand. */
const EXTRA: Record<string, [number, number[][]]> = {
  '→': [620, [[60, 230, 545, 230], [400, 345, 550, 230, 400, 115]]],
  '✓': [560, [[70, 260, 215, 40, 500, 570]]],
  '✗': [520, [[80, 480, 440, 40], [440, 480, 80, 40]]],
  '–': [420, [[60, 235, 360, 235]]],
  '—': [640, [[50, 235, 590, 235]]]
}

const ENT: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }
const decode = (s: string) =>
  s.replace(/&(#x[\da-f]+|#\d+|\w+);/gi, (m, e: string) =>
    e[0] === '#' ? String.fromCodePoint(e[1]!.toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10)) : (ENT[e] ?? m))

export function parseFace(svg: string): Face {
  const G: Face = {}
  for (const [, attrs] of svg.matchAll(/<glyph\b([^>]*?)\/?>/g)) {
    const a: Record<string, string> = {}
    for (const [, k, v] of attrs!.matchAll(/([\w-]+)="([^"]*)"/g)) a[k!] = v!
    if (a.unicode == null) continue
    const paths: number[][] = []
    // Mostly M/L polylines; the few C segments are read as their control points, close enough at text size.
    for (const tok of (a.d ?? '').match(/[A-Za-z]|-?[\d.]+(?:e-?\d+)?/g) ?? []) {
      if (tok === 'M') paths.push([])
      else if (!/[A-Za-z]/.test(tok)) paths[paths.length - 1]?.push(+tok)
    }
    G[decode(a.unicode)] = { adv: +(a['horiz-adv-x'] ?? 378), paths: paths.filter((p) => p.length >= 4) }
  }
  for (const [c, [adv, paths]] of Object.entries(EXTRA)) G[c] = { adv, paths: paths.map((p) => p.slice()) }
  for (const g of Object.values(G)) {
    const xs = g.paths.flatMap((p) => p.filter((_, i) => i % 2 === 0))
    if (!xs.length) { g.adv = SPACE; continue }
    const lo = Math.min(...xs), hi = Math.max(...xs)
    for (const p of g.paths) for (let i = 0; i < p.length; i += 2) p[i]! -= lo - TRACK / 2
    g.adv = hi - lo + TRACK
  }
  return G
}

const rng = (seed: number) => {
  let s = (Math.abs(Math.floor(seed)) % 2147483646) + 1
  return () => (s = (s * 16807) % 2147483647) / 2147483647
}

/** Catmull-Rom through the points, as an SVG path. Keeps the hand's curves from reading as straight segments. */
function smooth(P: [number, number][]): string {
  const f = (n: number) => Math.round(n * 10) / 10
  if (P.length < 3) return `M${P.map(([x, y]) => `${f(x)} ${f(y)}`).join('L')}`
  let d = `M${f(P[0]![0])} ${f(P[0]![1])}`
  for (let i = 0; i < P.length - 1; i++) {
    const a = P[Math.max(0, i - 1)]!, b = P[i]!, c = P[i + 1]!, e = P[Math.min(P.length - 1, i + 2)]!
    d += `C${f(b[0] + (c[0] - a[0]) / 6)} ${f(b[1] + (c[1] - a[1]) / 6)} ${f(c[0] - (e[0] - b[0]) / 6)} ${f(c[1] - (e[1] - b[1]) / 6)} ${f(c[0])} ${f(c[1])}`
  }
  return d
}

export interface Stroke { d: string; len: number; ch: number }
export interface Written { strokes: Stroke[]; width: number; height: number; weight: number }

/** Lays out text in px. `width` wraps on words; each letter gets a small seeded wobble in size, slant and baseline. */
export function write(face: Face, text: string, { size = 24, width = Infinity, seed = 1 } = {}): Written {
  const em = size / 1000
  const glyph = (c: string) => face[c] ?? face[' '] ?? { adv: SPACE, paths: [] }
  const adv = (s: string) => [...s].reduce((w, c) => w + glyph(c).adv * em, 0)
  const lines: string[] = []
  for (const para of text.split('\n')) {
    let line = ''
    for (const word of para.split(/(?<=\s)/)) {
      if (line && adv((line + word).trimEnd()) > width) { lines.push(line.trimEnd()); line = '' }
      line += word
    }
    lines.push(line.trimEnd())
  }
  const R = rng(seed * 97 + 13), strokes: Stroke[] = []
  let wMax = 0, ch = 0
  lines.forEach((line, li) => {
    const base = size * 0.95 + li * size * LINE, drift = (R() - 0.5) * 0.008
    let x = 0
    for (const c of line) {
      const g = glyph(c), k = em * (1 + (R() - 0.5) * 0.05), sl = SLANT + (R() - 0.5) * 0.04
      const y0 = base + (R() - 0.5) * 0.024 * size + drift * x
      for (const p of g.paths) {
        const P: [number, number][] = []
        let len = 0
        for (let i = 0; i < p.length; i += 2) {
          const gy = p[i + 1]! * (p[i + 1]! < 0 ? DESCENDER : 1)
          P.push([x + (p[i]! + gy * sl) * k, y0 - gy * k])
          if (i) len += Math.hypot(P[P.length - 1]![0] - P[P.length - 2]![0], P[P.length - 1]![1] - P[P.length - 2]![1])
        }
        strokes.push({ d: smooth(P), len, ch })
      }
      x += g.adv * em
      ch++
    }
    wMax = Math.max(wMax, x)
  })
  return { strokes, width: wMax, height: size * (0.95 + 0.35 + (lines.length - 1) * LINE), weight: Math.max(0.078 * size, 0.95) }
}

let face: Promise<Face> | undefined
/** Same-origin static file, nothing leaves the machine. */
export const loadFace = () => (face ??= fetch('/fonts/EMSTech.svg').then((r) => r.text()).then(parseFace))
