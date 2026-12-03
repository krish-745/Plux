/*
 * Funda's page turn: Liquid Glass's sweep (glass-sweep.ts) in our warm sky glow. For the few big moments only: the
 * onboarding entering the app, and picking your path on the Fork. Never an ordinary screen change or a Plux view swap:
 * those keep the page's own short fade, and the wave keeps its weight because it is rare.
 *
 *   sweepInto(() => (location.hash = 'today'))                      // a wave rises from below, the new view behind it
 *   sweepInto(go, { from: button, work: save() })                    // a ring out of what was pressed, once `save()` settles
 *
 * It returns false when nothing plays (reduced motion, no WebGL2, no view transitions, a hidden tab, a sweep already
 * on screen). `change` still runs then, at once, so the caller never has to turn the page itself. Nothing is fetched.
 */
import { sweepFrom, sweepPage, type SweepFrom, type SweepOptions } from './glass-sweep'

export { pullPage, sweepFrom, sweepPage, SWEEP, type SweepFrom, type SweepOptions } from './glass-sweep'

/** Deep sky, the warm glow, the brand amber's light, the pale of the glow's edge: back of the wake to its front. */
export const GLOW_SWEEP = ['#2f66b8', '#e9876b', '#f0b36a', '#fbe7c6'] as const

/** A quicker turn than the kit's showcase: the lean is felt, not watched. */
const QUICK: SweepOptions['tune'] = { gather: 420, snap: 360, run: 1300, release: 700 }

export type SweepIntoOptions = {
  /** Where the wave starts: a side of the screen (default `bottom`, where the glow rises from), or the element that was pressed (a ring out of it). */
  from?: SweepFrom | Element
  /** What the page waits on before it turns (a route that loads, a request). Default: nothing. */
  work?: Promise<unknown>
  /** The kit's full, slow lean (1.5 s at the least) instead of the quick one. */
  slow?: boolean
  /** Four colours of your own, deep to pale. Default: GLOW_SWEEP. */
  colors?: readonly string[]
}

/** Runs `change`, then waits two frames so a React state update has painted before the transition takes its picture. */
function settle(change: () => unknown) {
  const out = change()
  return Promise.resolve(out).then(() => new Promise<void>((done) => requestAnimationFrame(() => requestAnimationFrame(() => done()))))
}

export function sweepInto(change: () => unknown, opts: SweepIntoOptions = {}): boolean {
  const { from = 'bottom', work = Promise.resolve(), slow = false, colors = GLOW_SWEEP } = opts
  if (typeof window === 'undefined') {
    change()
    return false
  }
  const place = typeof from === 'string' ? { at: { x: innerWidth / 2, y: from === 'top' ? 0 : innerHeight }, from } : sweepFrom(from, 'center')
  const ok = sweepPage({ ...place, colors, work, tune: slow ? undefined : QUICK, change: () => settle(change) })
  if (!ok) change()
  return ok
}
