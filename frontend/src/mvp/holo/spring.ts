/**
 * Springs and the one clock every holo animation runs on. Ported from the team's own card-pack demo (see NOTICE.md):
 * a damped spring set by SwiftUI's (response, bounce) pair, stepped at 240 Hz so stiff ones stay stable on slow frames.
 */

export class Spring {
  x: number
  to: number
  v = 0
  k = 0
  c = 0
  constructor(x: number, response = 0.5, bounce = 0) {
    this.x = this.to = x
    this.set(response, bounce)
  }
  /** response: seconds for one swing; bounce: 0 is critically damped, 0.3 overshoots once and visibly. */
  set(response: number, bounce = 0) {
    this.k = (2 * Math.PI / response) ** 2
    this.c = (4 * Math.PI * (1 - bounce)) / response
    return this
  }
  step(h: number) {
    this.v += (this.k * (this.to - this.x) - this.c * this.v) * h
    this.x += this.v * h
  }
  /** jump straight to a value, at rest */
  snap(x: number) {
    this.x = this.to = x
    this.v = 0
  }
  /** close enough to its target, and slow enough, that a frame would not show the difference */
  still(eps = 0.5) {
    return Math.abs(this.to - this.x) < eps && Math.abs(this.v) < eps * 4
  }
}

/** a set of named springs sharing one (response, bounce) */
export function pose<K extends string>(o: Record<K, number>, response: number, bounce: number): Record<K, Spring> {
  const out = {} as Record<K, Spring>
  for (const k in o) out[k] = new Spring(o[k], response, bounce)
  return out
}

/** steps every spring by dt seconds, in 240 Hz substeps */
export function stepAll(springs: Spring[], dt: number) {
  const n = Math.max(1, Math.ceil(dt * 240))
  const h = dt / n
  for (let i = 0; i < n; i++) for (const s of springs) s.step(h)
}

export const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))

/**
 * One rAF loop for every holo card on the page, so their springs read the same time. `clock.scale` slows it down
 * (the frame-strip script sets it through `window.__holoClock`), and frames are clamped to 50 ms so a tab coming
 * back from the background does not fling a card across the screen.
 */
export const clock = { scale: 1 }
type Tick = (dt: number, t: number) => void
const ticks = new Set<Tick>()
let raf = 0
let last = 0
let t = 0
function frame(now: number) {
  const dt = Math.min(0.05, (now - last) / 1000) * clock.scale
  last = now
  t += dt
  for (const f of [...ticks]) f(dt, t)
  raf = ticks.size ? requestAnimationFrame(frame) : 0
}
export function onTick(f: Tick) {
  ticks.add(f)
  if (!raf && typeof requestAnimationFrame !== 'undefined') {
    last = performance.now()
    raf = requestAnimationFrame(frame)
  }
  return () => {
    ticks.delete(f)
  }
}
if (typeof window !== 'undefined') (window as unknown as { __holoClock: typeof clock }).__holoClock = clock
