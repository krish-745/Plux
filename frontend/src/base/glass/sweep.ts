/*
 * Funda's page turn. It used to be Liquid Glass's sweep (a wave or a ring); since 5 Dec it is the toast's lean
 * everywhere: the page leans in towards what was pressed and softens in the toast's wide ring, and the change lands
 * as it lets go (glass-gather.ts).
 *
 *   sweepInto(() => (location.hash = 'today'))                      // leans towards the bottom centre
 *   sweepInto(go, { from: button, work: save() })                    // leans towards the button, once `save()` settles
 *
 * It returns false when nothing plays (reduced motion, no WebGL2, a hidden tab). `change` still runs then, at once,
 * so the caller never has to turn the page itself. Nothing is fetched.
 */
import { type SweepFrom } from './glass-sweep'
import { GATHER, gatherPage } from './glass-gather'

export { pullPage, sweepFrom, sweepPage, SWEEP, type SweepFrom, type SweepOptions } from './glass-sweep'

/** Deep sky, the warm glow, the brand amber's light, the pale of the glow's edge: back of the wake to its front. */
export const GLOW_SWEEP = ['#2f66b8', '#e9876b', '#f0b36a', '#fbe7c6'] as const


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
  const { from = 'bottom', work = Promise.resolve() } = opts
  if (typeof window === 'undefined') {
    change()
    return false
  }
  /* No ring or wave any more (lead, 5 Dec: "remove that ripple animation everywhere, I want the toast animation"):
     the page leans in towards what was pressed, the way it meets a toast (gatherPage), and the change lands as it
     lets go. `slow` and `colors` are kept for old callers and do nothing now. */
  const at =
    typeof from === 'string'
      ? { x: innerWidth / 2, y: from === 'top' ? 0 : from === 'left' ? innerHeight / 2 : innerHeight }
      : (() => {
          const r = from.getBoundingClientRect()
          return { x: r.left + r.width / 2, y: r.top + r.height / 2 }
        })()
  const played = !!gatherPage(at)
  if (!played && !opts.work) {
    change()
    return false
  }
  const lean = new Promise<void>((done) => setTimeout(done, played ? GATHER.in : 0))
  void Promise.all([lean, work]).then(() => settle(change))
  return played
}
