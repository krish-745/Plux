/**
 * Plux turns as a round body, not a cut-out. A ball's outline barely changes as it turns; what moves is what's on it.
 * So while it turns, the Guide's canvas is split by colour into its body (paper), its face plate (the dark visor, the
 * eyes are holes in it) and its tassel (amber), and put back together on a canvas of our own:
 *
 * - the head keeps its outline, about 7% narrower side-on (the body's slight oval). Above the cap line its top is
 *   redrawn from head.ts's own shape (a rounded box, 1 × 0.92 with corner 0.7, in ball units), so the cap can lift off;
 * - the face rides the sphere: cut into vertical strips, each strip at longitude φ₀ moves to φ₀ − θ, so it slides by
 *   r·sin, squeezes by cos towards the rim and is gone past it. From 90° to 270° the back shows, plain;
 * - a soft highlight and a terminator shade it as a lit ball, sliding a little with the turn, and only away from rest;
 * - the cap is a rigid square board: its outline narrows as it turns off its corner (to 71% at 45°, full again at 90°);
 *   the tassel hangs off its corner and orbits with it, to the other side and back.
 *
 * At rest (θ a whole turn) the Guide's own canvas shows instead, so its moods, beats and hover halftone are untouched.
 * The split is per pixel, at the canvas's own resolution, each frame while it turns.
 */
const BODY = [244, 241, 236]
const FACE = [26, 24, 50]
const STRIPS = 36
/* the head's shape in ball units (head.ts: round = box(x, y, 1, 0.92, 0.7)), the board's top, and the cap line */
const HW = 1
const HH = 0.92
const HR = 0.7
const CAP_TOP = 1.13
const CAP_LINE = -0.5
/* the tassel's anchor on the board's corner (head.ts TASSEL) */
const TASSEL_X = 1.1

export interface Sphere {
  face: HTMLElement
  show: HTMLCanvasElement
}

const mk = () => (typeof document === 'undefined' ? null : document.createElement('canvas'))
const work = mk()
const bodyC = mk()
const faceC = mk()
const tassC = mk()
const capC = mk()
let bodyD: ImageData | null = null
let faceD: ImageData | null = null
let tassD: ImageData | null = null

const clamp01 = (x: number) => Math.max(0, Math.min(1, x))

/** How far θ is from facing front, 0 to π. */
export const offRest = (theta: number) => {
  const t = (((theta % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI))
  return Math.min(t, 2 * Math.PI - t)
}

/** A rigid square board seen from the front, turned θ off its corner: its outline's width, 1 at θ = 0. */
export const boardWidth = (theta: number) => (Math.abs(Math.cos(theta + Math.PI / 4)) + Math.abs(Math.sin(theta + Math.PI / 4))) / Math.SQRT2

/** Where a point at longitude φ₀ on a ball of radius r lands after turning θ, and how much it squeezes. */
export function onBall(x: number, r: number, theta: number) {
  const s = Math.max(-1, Math.min(1, x / r))
  const p0 = Math.asin(s)
  const p = p0 - theta
  const c0 = Math.cos(p0)
  return { x: r * Math.sin(p), squeeze: c0 > 1e-3 ? Math.cos(p) / c0 : 0, front: Math.cos(p) > 0 }
}

function size(c: HTMLCanvasElement, w: number, h: number) {
  if (c.width !== w || c.height !== h) {
    c.width = w
    c.height = h
  }
}

/** Every frame. Returns the canvas the figure is showing (for the knockout to trace). */
export function paintSphere(v: Sphere, theta: number): HTMLCanvasElement | null {
  const src = v.face.querySelector<HTMLCanvasElement>('.gd-in > canvas')
  const off = offRest(theta)
  if (off < 0.004 || !src || !src.width || !work || !bodyC || !faceC || !tassC || !capC) {
    v.face.style.opacity = ''
    v.show.style.visibility = 'hidden'
    return src
  }
  /* follow the Guide's own beats (tilt, perk, hop), which move its inner spans */
  const gd = src.parentElement!.parentElement!
  const outer = v.show.parentElement!.parentElement!
  const t1 = getComputedStyle(gd).transform
  const t2 = getComputedStyle(src.parentElement!).transform
  outer.style.transform = t1 === 'none' ? '' : t1
  v.show.parentElement!.style.transform = t2 === 'none' ? '' : t2

  /* split the drawing at its own resolution: body, face plate, tassel */
  const W = src.width
  const H = src.height
  for (const c of [work, bodyC, faceC, tassC, capC]) size(c, W, H)
  const g = work.getContext('2d', { willReadFrequently: true })!
  g.clearRect(0, 0, W, H)
  g.drawImage(src, 0, 0, W, H)
  const px = g.getImageData(0, 0, W, H).data
  if (!bodyD || bodyD.width !== W) {
    bodyD = new ImageData(W, H)
    faceD = new ImageData(W, H)
    tassD = new ImageData(W, H)
  }
  const bd = bodyD.data
  const fd = faceD!.data
  const td = tassD!.data
  let top = H
  let bottom = -1
  let left = W
  let right = -1
  for (let i = 0, n = W * H; i < n; i++) {
    const o = i * 4
    const a = px[o + 3]!
    if (a === 0) {
      bd[o + 3] = fd[o + 3] = td[o + 3] = 0
      continue
    }
    /* canvas pixels are premultiplied-then-unpremultiplied on read: colours are straight */
    const r = px[o]!
    const gg = px[o + 1]!
    const b = px[o + 2]!
    const tq = clamp01((r - b - 40) / 60)
    const t = clamp01((240 - (r + gg + b) / 3) / 207)
    const ab = a * (1 - tq)
    bd[o] = BODY[0]!
    bd[o + 1] = BODY[1]!
    bd[o + 2] = BODY[2]!
    bd[o + 3] = ab
    fd[o] = FACE[0]!
    fd[o + 1] = FACE[1]!
    fd[o + 2] = FACE[2]!
    fd[o + 3] = ab * t
    td[o] = r
    td[o + 1] = gg
    td[o + 2] = b
    td[o + 3] = a * tq
    if (ab > 128) {
      const x = i % W
      const y = (i - x) / W
      if (y < top) top = y
      if (y > bottom) bottom = y
      if (x < left) left = x
      if (x > right) right = x
    }
  }
  if (bottom < 0) return src
  bodyC.getContext('2d')!.putImageData(bodyD, 0, 0)
  faceC.getContext('2d')!.putImageData(faceD!, 0, 0)
  tassC.getContext('2d')!.putImageData(tassD!, 0, 0)

  /* the ball's frame, read off the drawing: board top to chin is CAP_TOP + HH units */
  const u = (bottom + 1 - top) / (CAP_TOP + HH)
  const cy = bottom + 1 - HH * u
  const cx = (left + right + 1) / 2
  const lineY = cy + CAP_LINE * u
  const kb = 1 - 0.07 * Math.abs(Math.sin(theta))
  const R = HW * u
  const dome = () => {
    const p = new Path2D()
    p.roundRect(cx - HW * u, cy - HH * u, 2 * HW * u, 2 * HH * u, HR * u)
    return p
  }

  /* the cap alone: everything above the cap line, less the head's dome */
  const cg = capC.getContext('2d')!
  cg.globalCompositeOperation = 'copy'
  cg.drawImage(bodyC, 0, 0)
  cg.globalCompositeOperation = 'destination-in'
  cg.fillRect(0, 0, W, lineY)
  cg.globalCompositeOperation = 'destination-out'
  cg.fill(dome())

  const show = v.show
  size(show, W, H)
  const s = show.getContext('2d')!
  s.setTransform(1, 0, 0, 1, 0, 0)
  s.globalCompositeOperation = 'source-over'
  s.clearRect(0, 0, show.width, show.height)

  /* the head: the drawing below the cap line, its dome above, a touch narrower side-on */
  const narrow = (f: () => void) => {
    s.save()
    s.translate(cx, 0)
    s.scale(kb, 1)
    s.translate(-cx, 0)
    f()
    s.restore()
  }
  narrow(() => {
    s.save()
    s.beginPath()
    s.rect(0, lineY, W, H - lineY)
    s.clip()
    s.drawImage(bodyC, 0, 0)
    s.restore()
    s.save()
    s.beginPath()
    s.rect(0, 0, W, lineY + 0.5)
    s.clip()
    s.fillStyle = `rgb(${BODY.join(' ')})`
    s.fill(dome())
    s.restore()
  })

  /* the face rides the ball, strip by strip, only on the head */
  s.globalCompositeOperation = 'source-atop'
  const sw = (2 * R) / STRIPS
  for (let i = 0; i < STRIPS; i++) {
    const x0 = cx - R + i * sw
    /* both edges of the strip go onto the ball, so neighbours meet exactly; an edge past the rim stops at it */
    const a = onBall(x0 - cx, R, theta)
    const b = onBall(x0 + sw - cx, R, theta)
    if (!a.front && !b.front) continue
    const rim = (m: ReturnType<typeof onBall>, other: ReturnType<typeof onBall>) => (m.front ? m.x : Math.sign(other.x) * R)
    const xa = cx + rim(a, b) * kb
    const xb = cx + rim(b, a) * kb
    const lo = Math.min(xa, xb)
    const w = Math.abs(xb - xa)
    if (w < 0.05) continue
    s.drawImage(faceC, x0, 0, sw, H, lo - 0.25, 0, w + 0.5, H)
  }

  /* a lit ball: highlight upper left, terminator lower right, sliding a little with the turn; none at rest */
  const lit = clamp01(off / 0.6)
  const slide = -0.25 * R * Math.sin(theta)
  const hi = s.createRadialGradient(cx - 0.38 * R + slide, cy - 0.4 * R, 0, cx - 0.38 * R + slide, cy - 0.4 * R, 1.25 * R)
  hi.addColorStop(0, `rgb(255 255 255 / ${(0.35 * lit).toFixed(3)})`)
  hi.addColorStop(1, 'rgb(255 255 255 / 0)')
  s.fillStyle = hi
  s.fillRect(0, 0, W, H)
  const sh = s.createRadialGradient(cx - 0.3 * R + slide, cy - 0.3 * R, 0.75 * R, cx - 0.3 * R + slide, cy - 0.3 * R, 1.75 * R)
  sh.addColorStop(0, 'rgb(26 24 50 / 0)')
  sh.addColorStop(1, `rgb(26 24 50 / ${(0.32 * lit).toFixed(3)})`)
  s.fillStyle = sh
  s.fillRect(0, 0, W, H)
  s.globalCompositeOperation = 'source-over'

  /* the tassel orbits the board's corner: behind the head while it's round the back */
  const tx = TASSEL_X * u
  const tdx = tx * Math.cos(theta) - tx
  const behind = Math.sin(theta) > 0.15
  const tassel = () => s.drawImage(tassC, tdx, 0)
  if (behind) {
    s.globalCompositeOperation = 'destination-over'
    tassel()
    s.globalCompositeOperation = 'source-over'
  }

  /* the cap: a rigid board turning on top, a shade darker as it turns its side to the light */
  const bw = boardWidth(theta)
  s.save()
  s.translate(cx, 0)
  s.scale(bw, 1)
  s.translate(-cx, 0)
  s.drawImage(capC, 0, 0)
  s.globalCompositeOperation = 'source-atop'
  s.fillStyle = `rgb(26 24 50 / ${(0.1 * lit * (1 - bw) / 0.3).toFixed(3)})`
  s.fillRect(0, 0, W, lineY)
  s.restore()
  s.globalCompositeOperation = 'source-over'
  if (!behind) tassel()

  show.style.visibility = ''
  v.face.style.opacity = '0'
  return show
}
