/**
 * Two small reads on You (R-033, DLY-06, R-127, AIR-05), worked out by code from what the student did.
 *  - Sure and right: of the times they tapped "got it", how many the check then passed. Shown after 20 taps,
 *    used by the engine only after 50.
 *  - Solved alone: of the questions tried in a practice session with hints, how many with no hint at all.
 *    Shown once a session with hints has happened.
 * Sample data, fixed so it reads the same every time. `?reads=few` shows the not-enough-yet state.
 */
export const SHOW_AFTER = 20
export const ENGINE_AFTER = 50

/** One "got it" tap and whether the check that followed passed. */
export type Judgment = { sure: true; right: boolean }
/** One practice question: did they reach for a hint? */
export type Attempt = { hinted: boolean; right: boolean }

export function sureAndRight(js: Judgment[]) {
  const right = js.filter((j) => j.right).length
  return { right, of: js.length, shown: js.length >= SHOW_AFTER, used: js.length >= ENGINE_AFTER, toGo: Math.max(0, SHOW_AFTER - js.length) }
}

export function soloRate(as: Attempt[]) {
  const alone = as.filter((a) => !a.hinted && a.right).length
  return { alone, of: as.length, shown: as.some((a) => a.hinted) }
}

const pattern = (n: number, every: number) => Array.from({ length: n }, (_, i) => (i * 7 + 3) % every !== 0)

export function sampleReads(search = typeof location === 'undefined' ? '' : location.search) {
  const few = new URLSearchParams(search).get('reads') === 'few'
  const judgments: Judgment[] = pattern(few ? 12 : 26, 5).map((right) => ({ sure: true, right }))
  const attempts: Attempt[] = few ? [] : pattern(14, 3).map((ok, i) => ({ hinted: !ok, right: ok || i % 2 === 0 }))
  return { judgments, attempts }
}
