import type { BotFrame } from '@/bot/engine'
import { PROFILE_SAMPLES as N } from '@/bot/profiles'
import { HEAD_HI, HEAD_LO, SUB, TASSEL } from './head'

/**
 * Renders an engine frame as flat ink: a solid body, a cut-out visor, two pill eyes.
 * Every position, size and time comes from the frame. Nothing here animates by itself.
 */
const VB = 158
const NUM = /-?\d+(?:\.\d+)?/g
const TENSION = 1 / 6

export interface Tone {
  body: string
  face: string
  /** The brand tassel is amber on every surface (docs/brand/notes.md); a tone overrides it only where amber would vanish. */
  tassel?: string
}

export const TASSEL_AMBER = '#d8a25e'

export const TONES: Record<string, Tone> = {
  Ink: { body: '#1e1e1e', face: '#f4f1ec' },
  Paper: { body: '#f4f1ec', face: '#1e1e1e' },
  /** Paper body; the visor takes the deepest tone of the current sky. */
  Moon: { body: '#f4f1ec', face: '#1a1832' },
  Iris: { body: '#615cf5', face: '#f4f1ec' },
  Navy: { body: '#254b84', face: '#ddebf6' },
  Pine: { body: '#457958', face: '#e8f5e5' },
  Maroon: { body: '#40242b', face: '#f9f2ae' },
  Marigold: { body: '#c9742a', face: '#f9f2ae', tassel: '#f9f2ae' }
}

export type V = [number, number]

const polar = (r: number, i: number, total: number): V => {
  const a = (i / total) * Math.PI * 2
  return [r * Math.cos(a), r * Math.sin(a)]
}

function bezier(pts: V[], i: number, t: number): V {
  const at = (k: number) => pts[(i + k + N) % N]!
  const [p0, p1, p2, p3] = [at(-1), at(0), at(1), at(2)]
  const u = 1 - t
  const [a, b, c, d] = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t]
  const axis = (k: 0 | 1) =>
    a * p1[k] + b * (p1[k] + (p2[k] - p0[k]) * TENSION) + c * (p2[k] - (p3[k] - p1[k]) * TENSION) + d * p2[k]
  return [axis(0), axis(1)]
}

const REST: V[] = HEAD_LO.map((r, i) => polar(r, i, N))

/** What the 64-sample curve misses at each fine sample, as a vector in rest coordinates. */
const DETAIL: V[] = HEAD_HI.map((r, i) => {
  const [x, y] = polar(r, i, HEAD_HI.length)
  const [lx, ly] = bezier(REST, Math.floor(i / SUB), (i % SUB) / SUB)
  return [x - lx, y - ly]
})

function invert3(m: number[]): number[] {
  const [a, b, c, d, e, f, g, h, i] = m as [number, number, number, number, number, number, number, number, number]
  const A = e * i - f * h
  const B = c * h - b * i
  const C = b * f - c * e
  const det = a * A + d * B + g * C
  return [A, B, C, f * g - d * i, a * i - c * g, c * d - a * f, d * h - e * g, b * g - a * h, a * e - b * d].map(
    (v) => v / det
  )
}

function smooth(v: number) {
  const x = Math.min(1, Math.max(0, v))
  return x * x * (3 - 2 * x)
}

/** Least-squares affine map from a rest outline to a frame, and how far the frame is from it. */
function fitterFor(radii: number[]) {
  const rest = radii.map((r, i) => polar(r, i, N))
  const m = new Array(9).fill(0) as number[]
  for (const [x, y] of rest) {
    const row = [x, y, 1]
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) m[r * 3 + c]! += row[r]! * row[c]!
  }
  const inv = invert3(m)
  return (pts: V[]) => {
    const solve = (k: 0 | 1) => {
      const rhs = [0, 0, 0]
      pts.forEach((p, i) => {
        rhs[0]! += rest[i]![0] * p[k]
        rhs[1]! += rest[i]![1] * p[k]
        rhs[2]! += p[k]
      })
      return [0, 1, 2].map((r) => inv[r * 3]! * rhs[0]! + inv[r * 3 + 1]! * rhs[1]! + inv[r * 3 + 2]! * rhs[2]!)
    }
    const fx = solve(0)
    const fy = solve(1)
    let err = 0
    pts.forEach((p, i) => {
      const [x, y] = rest[i]!
      err += (fx[0]! * x + fx[1]! * y + fx[2]! - p[0]) ** 2 + (fy[0]! * x + fy[1]! * y + fy[2]! - p[1]) ** 2
    })
    const size = Math.sqrt(Math.abs(fx[0]! * fy[1]! - fx[1]! * fy[0]!))
    return { fx, fy, size, off: size > 1e-3 ? Math.sqrt(err / N) / size : 1 }
  }
}

const fitHead = fitterFor(HEAD_LO)

export function fitRest(pts: V[]) {
  const { fx, fy, size, off } = fitHead(pts)
  // Close to the rest shape AND near full size: a body shrunk to a dot wears no cap.
  return { fx, fy, near: (1 - smooth((off - 0.025) / 0.03)) * smooth((size / 100 - 0.6) / 0.3) }
}

/** How close a frame's outline is to another profile, 0 to 1. Blends as the engine morphs. */
export function likeness(radii: number[]) {
  const fit = fitterFor(radii)
  return (pts: V[]) => 1 - smooth((fit(pts).off - 0.02) / 0.05)
}

export function parsePoints(bodyPath: string): V[] {
  const n = bodyPath.match(NUM)!.map(Number)
  const pts: V[] = new Array(N)
  // "M x y", then six numbers per cubic ending on samples 1, 2, ... 63, 0.
  for (let i = 0; i < N; i++) pts[(i + 1) % N] = [n[2 + i * 6 + 4]!, n[2 + i * 6 + 5]!]
  return pts
}

export function centroid(pts: V[]): V {
  let area = 0
  let cx = 0
  let cy = 0
  pts.forEach((p, i) => {
    const q = pts[(i + 1) % N]!
    const c = p[0] * q[1] - q[0] * p[1]
    area += c
    cx += (p[0] + q[0]) * c
    cy += (p[1] + q[1]) * c
  })
  if (Math.abs(area) < 1e-3) return [pts[0]![0], pts[0]![1]]
  return [cx / (3 * area), cy / (3 * area)]
}

function outline(pts: V[], fit: ReturnType<typeof fitRest>) {
  const path = new Path2D()
  const { fx, fy, near } = fit
  for (let i = 0; i < N; i++) {
    for (let j = 0; j < SUB; j++) {
      const [x, y] = bezier(pts, i, j / SUB)
      const [dx, dy] = DETAIL[i * SUB + j]!
      const px = x + near * (fx[0]! * dx + fx[1]! * dy)
      const py = y + near * (fy[0]! * dx + fy[1]! * dy)
      if (i + j === 0) path.moveTo(px, py)
      else path.lineTo(px, py)
    }
  }
  path.closePath()
  return path
}

/** Half-extents of the body along its horizontal and vertical, so the visor shrinks with it. */
export function reach(pts: V[], c: V): V {
  let hx = Infinity
  let hy = Infinity
  for (const p of pts) {
    const dx = Math.abs(p[0] - c[0])
    const dy = Math.abs(p[1] - c[1])
    if (dy < dx * 0.2) hx = Math.min(hx, dx)
    if (dx < dy * 0.2) hy = Math.min(hy, dy)
  }
  return [hx === Infinity ? 0 : hx, hy === Infinity ? 0 : hy]
}

/** The face plate: a soft oval with a small dip at the top, under the cap. */
function facePlate(cx: number, cy: number, hw: number, hh: number, angle: number) {
  const path = new Path2D()
  const power = 2 / 2.7
  const [ca, sa] = [Math.cos(angle), Math.sin(angle)]
  for (let i = 0; i < 240; i++) {
    const a = (i / 240) * Math.PI * 2
    const [c, s] = [Math.cos(a), Math.sin(a)]
    const x = Math.sign(c) * Math.abs(c) ** power * hw
    const dip = s < 0 ? Math.exp(-((x / (hw * 0.24)) ** 2)) * Math.min(1, -s * 2) : 0
    const y = Math.sign(s) * Math.abs(s) ** power * hh + hh * 0.2 * dip
    const px = cx + x * ca - y * sa
    const py = cy + x * sa + y * ca
    if (i === 0) path.moveTo(px, py)
    else path.lineTo(px, py)
  }
  path.closePath()
  return path
}

interface Eye {
  path: Path2D
  m: number[]
  alpha: number
}

function fillEyes(ctx: CanvasRenderingContext2D, eyes: Eye[], colour: string) {
  ctx.fillStyle = colour
  for (const eye of eyes) {
    ctx.save()
    const [a, b, c, d, e, f] = eye.m as [number, number, number, number, number, number]
    ctx.transform(a, b, c, d, e, f)
    ctx.globalAlpha = eye.alpha
    ctx.fill(eye.path)
    ctx.restore()
  }
}

/** Hangs off the cap and swings against the gaze. Exists only while the body is at rest shape. */
function drawTassel(ctx: CanvasRenderingContext2D, fit: ReturnType<typeof fitRest>, sway: number, alpha: number, colour: string) {
  const { fx, fy } = fit
  const map = (x: number, y: number): V => [fx[0]! * x + fx[1]! * y + fx[2]!, fy[0]! * x + fy[1]! * y + fy[2]!]
  const { x, y, length } = TASSEL
  const swing = (l: number): V => map(x + Math.sin(sway) * l, y + Math.cos(sway) * l)
  const size = Math.sqrt(Math.abs(fx[0]! * fy[1]! - fx[1]! * fy[0]!))
  const [a, b, c] = [map(x, y), swing(length * 0.68), swing(length)]
  ctx.globalAlpha = alpha
  ctx.strokeStyle = colour
  ctx.lineCap = 'round'
  ctx.lineWidth = size * 0.05
  ctx.beginPath()
  ctx.moveTo(a[0], a[1])
  ctx.lineTo(b[0], b[1])
  ctx.stroke()
  ctx.lineWidth = size * 0.13
  ctx.beginPath()
  ctx.moveTo(b[0], b[1])
  ctx.lineTo(c[0], c[1])
  ctx.stroke()
  ctx.globalAlpha = 1
}

function fillDots(ctx: CanvasRenderingContext2D, frame: BotFrame, colour: string) {
  ctx.fillStyle = colour
  for (const dot of frame.dots) {
    ctx.globalAlpha = dot.opacity
    ctx.beginPath()
    ctx.arc(dot.x, dot.y, dot.r, 0, Math.PI * 2)
    ctx.fill()
  }
  ctx.globalAlpha = 1
}

export function paint(ctx: CanvasRenderingContext2D, frame: BotFrame, px: number, tone: Tone) {
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.clearRect(0, 0, px, px)
  const k = px / (VB * 2)
  ctx.setTransform(k, 0, 0, k, px / 2, px / 2)

  if (frame.dotsBehind) fillDots(ctx, frame, tone.body)

  const pts = parsePoints(frame.bodyPath)
  const fit = fitRest(pts)
  const body = outline(pts, fit)
  /* The tassel goes down first, so the brim's edge covers where the thread leaves the cap: no seam, as in the brand mascot. */
  if (fit.near > 0.01) {
    const gaze = frame.eyes.length
      ? frame.eyes.reduce((sum, e) => sum + Number(e.matrix.match(NUM)![4]), 0) / frame.eyes.length - fit.fx[2]!
      : 0
    drawTassel(ctx, fit, (-gaze / (fit.fx[0]! || 1)) * 0.7, fit.near * frame.bodyAlpha, tone.tassel ?? TASSEL_AMBER)
  }

  ctx.globalAlpha = frame.bodyAlpha
  ctx.fillStyle = tone.body
  ctx.fill(body)
  ctx.globalAlpha = 1

  if (frame.notch) {
    ctx.globalCompositeOperation = 'destination-out'
    ctx.beginPath()
    ctx.arc(frame.notch.x, frame.notch.y, frame.notch.r, 0, Math.PI * 2)
    ctx.fill()
    ctx.globalCompositeOperation = 'source-over'
  }

  const eyes: Eye[] = frame.eyes.map((e) => ({
    path: new Path2D(e.d),
    m: e.matrix.match(NUM)!.map(Number),
    alpha: e.alpha
  }))

  if (eyes.length) {
    const blended = centroid(pts)
    const c: V = [
      blended[0] + (fit.fx[2]! - blended[0]) * fit.near,
      blended[1] + (fit.fy[2]! - blended[1]) * fit.near
    ]
    const mid: V = [
      eyes.reduce((s, e) => s + e.m[4]!, 0) / eyes.length,
      eyes.reduce((s, e) => s + e.m[5]!, 0) / eyes.length
    ]
    const tilt = eyes.length === 2 ? Math.atan2(eyes[1]!.m[5]! - eyes[0]!.m[5]!, eyes[1]!.m[4]! - eyes[0]!.m[4]!) : 0
    const [hx, hy] = reach(pts, c)
    const alpha = Math.max(...eyes.map((e) => e.alpha))
    // The plate opens and closes with the eyes' fade, so a flat character never turns grey.
    const open = alpha * alpha * (3 - 2 * alpha)
    const plate = facePlate(
      c[0] + (mid[0] - c[0]) * 0.55 + fit.fx[1]! * 0.09 * fit.near,
      c[1] + (mid[1] - c[1]) * 0.5 + fit.fy[1]! * 0.09 * fit.near,
      hx * (0.62 + 0.18 * fit.near) * open,
      hy * (0.5 + 0.12 * fit.near) * open,
      tilt
    )
    const solid = eyes.map((e) => ({ ...e, alpha: 1 }))
    // Eyes that slide past the plate flip to its colour, so they never vanish into the body.
    if (alpha > 0.99) fillEyes(ctx, solid, tone.face)
    ctx.save()
    ctx.clip(body)
    ctx.fillStyle = tone.face
    ctx.fill(plate)
    ctx.clip(plate)
    fillEyes(ctx, solid, tone.body)
    ctx.restore()
  }

  if (!frame.dotsBehind) fillDots(ctx, frame, tone.body)
  if (frame.notif) {
    ctx.fillStyle = tone.body
    ctx.beginPath()
    ctx.arc(frame.notif.x, frame.notif.y, frame.notif.r, 0, Math.PI * 2)
    ctx.fill()
  }
}
