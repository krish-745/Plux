/**
 * The pull-up "next place" card's maths, ported 1:1 from agentiquette.dev's end-of-chapter peek (its chunk 26a8…,
 * read 5 Dec): the constants, the rubber band, the pull's spring, the flick classifier and the commit's spring run.
 * No DOM and no clock, so every number here is testable. The numbers are theirs; don't tidy them.
 */

export const PEEK = {
  /** how far (px of raw pull) a push has to gather before it commits */
  COMMIT: 560,
  /** a wheel step is capped to this many px of raw delta */
  STEP_MAX: 140,
  /** OURS, not theirs: a push counts this many times over, so one decent flick (about 1 to 1.3 of them) commits, not three */
  GAIN: 2,
  /** OURS: the pull-down at a page's top is for a deliberate push, so it counts less */
  GAIN_START: 1.2,
  /** OURS: a pull only arms after the page has rested at its edge this long (ms). Arriving at an edge, by a flick's
      momentum or by scrolling on up, never counts as pushing past it. The top asks for longer: scrolling up to go back
      is common, pushing past the top is rare. */
  DWELL_END: 350,
  DWELL_START: 800,
  /** OURS: events a burst needs before it can pull at the top: a hand on a trackpad, not a wheel's lone notches */
  START_EVENTS: 3,
  /** rubber band: the card follows 0.7 of the pull, softened against the viewport height */
  RUBBER: 0.7,
  /** scrolling back up eats the pull 1.5x as fast as it was made */
  BACK_OUT: 1.5,
  /** a step bigger than this (px) is a coarse (mouse wheel) one */
  FINE: 16,
  HOLD_FINE_MS: 1000,
  HOLD_COARSE_MS: 1000,
  /** a flick counts as driven once its trend reaches this (settled gesture / the first wheel events) */
  DRIVEN: 0.85,
  DRIVEN_EARLY: 0.98,
  /** a flick that has to re-arm at the end needs a trend this strong */
  REARM: 1.3,
  /** ms after mount before a pull can arm */
  ARM_MS: 400,
  /** a wheel burst has ended after this many ms of quiet */
  CHAIN_GAP_MS: 110,
  /** within this many px of the end counts as the end for a fresh burst */
  NEAR_END: 48,
  /** how far under the page the card shows before any pull */
  APPROACH: 0.45,
  /** the card's travel: veil at 0.75, page recedes by 0.06, scrim and card scale by the commit's share */
  DIM: 0.75,
  RECEDE: 0.06,
  /* theirs are 0.12 and 56: the page behind kept shrinking and rising as the card flew. Ours barely moves: the card is the motion. */
  LEAVE_RECEDE: 0.03,
  LEAVE_RISE: 16,
  /** ms the veil takes to cover the card on commit */
  VEIL_MS: 180,
  /** the commit's spring rate (1/s) */
  RISE_RATE: 15,
  /** how long to wait for the route before giving up and letting go */
  GIVE_UP_MS: 10000,
  /** touch: raw px of finger travel that equal COMMIT */
  TOUCH_COMMIT: 200,
} as const

const clamp01 = (x: number) => Math.min(1, Math.max(0, x))
export { clamp01 }

/** The soft wall: raw pull `e` (px) -> card travel (px), approaching RUBBER * viewport height and never reaching it. */
export function ease(e: number, viewH: number, reduced = false) {
  if (reduced) return 0
  return (PEEK.RUBBER * e * viewH) / (viewH + PEEK.RUBBER * e)
}

/** The slope of `ease` at `e`: how much of a velocity survives into the card's travel. */
export function slope(e: number, viewH: number) {
  const k = viewH + PEEK.RUBBER * e
  return (PEEK.RUBBER * viewH * viewH) / (k * k)
}

/** The pull's spring (stiffness 1500, damping 200), stepped 2 ms at a time: from `x`, speed `v`, towards `target`. */
export function pullSpring(x: number, v: number, target: number, dt: number) {
  for (let left = dt; left > 0; left -= 0.002) {
    const h = Math.min(left, 0.002)
    v += (1500 * (target - x) - 200 * v) * h
    x += v * h
  }
  return { x, v }
}

export interface Tick {
  /** event time, ms */
  t: number
  /** |delta|, px */
  a: number
}

/**
 * Is a burst of wheel events a hand pushing (rising) or a trackpad's momentum tail (falling)? Ratio of the mean size
 * of the last 40 ms of events to the mean of those 80-180 ms ago; `settled` once there are events that old.
 */
export function trend(ticks: Tick[], now: number) {
  let recent = 0
  let nRecent = 0
  let old = 0
  let nOld = 0
  for (const k of ticks) {
    const age = now - k.t
    if (age <= 40) (recent += k.a), (nRecent += 1)
    else if (age >= 80 && age <= 180) (old += k.a), (nOld += 1)
  }
  const last = ticks[ticks.length - 1]!.a
  const before = ticks.length > 1 ? ticks[ticks.length - 2]!.a : last
  return nOld ? { ratio: recent / nRecent / (old / nOld), settled: true } : { ratio: last / before, settled: false }
}

export interface SpringRun {
  ms: number
  /** 0..1 progress at 49 evenly spaced moments */
  steps: number[]
  /** the first ms at which the remaining share of `dist` is <= `px` */
  within: (px: number) => number
}

/**
 * The commit's flight: a critically-damped-ish spring (rate `rate`) over `dist` px, started with speed `v` px/s so the
 * card carries the push's speed on. Sampled into 49 steps for the Web Animations API.
 */
export function springRun(dist: number, v: number, rate: number): SpringRun {
  const span = 9 / rate
  const lead = dist > 1 ? Math.max(0, rate - Math.max(0, v) / dist) : rate
  const at = (s: number) => 1 - (1 + lead * s) * Math.exp(-rate * s)
  const steps: number[] = []
  for (let i = 0; i <= 48; i++) steps.push(i === 48 ? 1 : at((i / 48) * span))
  return {
    ms: span * 1000,
    steps,
    within: (px) => {
      for (let ms = 0; ms < span * 1000; ms += 8) if ((1 - at(ms / 1000)) * dist <= px) return ms
      return span * 1000
    },
  }
}

/** A centred element's `translate` with an extra y (px): the grabber is centred by translate, so it rides on top of that. */
export const ride = (y: number, below = false) => `-50% calc(${below ? '50%' : '-50%'} + ${y.toFixed(2)}px)`
