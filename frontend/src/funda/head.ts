import { PROFILE_SAMPLES } from '@/bot/profiles'

/**
 * Funda's head, as signed distance shapes in units of the resting ball (y points down).
 * A round head under a slightly tilted mortarboard.
 * The engine only ever sees the round head: it pins the eyes to the outline, so a cap in
 * that outline would throw them outward whenever the gaze moved towards it. The renderer
 * adds the cap and the fine corners back whenever the body is close to its resting form.
 */
export const SUB = 24
const HI = PROFILE_SAMPLES * SUB

const box = (x: number, y: number, hw: number, hh: number, r: number) => {
  const dx = Math.abs(x) - hw + r
  const dy = Math.abs(y) - hh + r
  return Math.hypot(Math.max(dx, 0), Math.max(dy, 0)) + Math.min(Math.max(dx, dy), 0) - r
}

const smin = (a: number, b: number, k: number) => {
  const h = Math.max(k - Math.abs(a - b), 0) / k
  return Math.min(a, b) - (h * h * k) / 4
}

/** Where the tassel hangs from, in the same units. */
export const TASSEL = { x: 1.1, y: -0.9, length: 0.55 }

const TILT = (-5 * Math.PI) / 180

function board(x: number, y: number) {
  const px = x * Math.cos(TILT) + (y + 0.86) * Math.sin(TILT)
  const py = -x * Math.sin(TILT) + (y + 0.86) * Math.cos(TILT)
  const [a, b] = [1.26, 0.27]
  return (Math.abs(px) * b + Math.abs(py) * a - a * b) / Math.hypot(a, b) - 0.04
}

const round = (x: number, y: number) => box(x, y, 1, 0.92, 0.7)
const capped = (x: number, y: number) => smin(round(x, y), board(x, y), 0.04)

function radiusAt(shape: (x: number, y: number) => number, theta: number) {
  const c = Math.cos(theta)
  const s = Math.sin(theta)
  let t = 1.7
  while (t > 0 && shape(c * t, s * t) > 0) t -= 0.004
  let hi = t + 0.004
  let lo = t
  for (let i = 0; i < 14; i++) {
    const mid = (lo + hi) / 2
    if (shape(c * mid, s * mid) > 0) hi = mid
    else lo = mid
  }
  return lo
}

const angle = (i: number, total: number) => (i / total) * Math.PI * 2

export const HEAD_HI = Array.from({ length: HI }, (_, i) => radiusAt(capped, angle(i, HI)))
export const HEAD_LO = Array.from({ length: PROFILE_SAMPLES }, (_, i) => radiusAt(round, angle(i, PROFILE_SAMPLES)))
