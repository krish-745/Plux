/**
 * The lesson arc (BRD-02..08) and how a lesson's steps become evidence. Shared by the Board, which plays scenes.
 * The step names are the PRD's: why this matters, build it, the rule, your turn, walk it, on your own, say it back.
 */
import { meetsBar } from '@/mvp/evidence'

export type Strength = 'strong' | 'medium' | 'weak'
export interface Evidence { what: string; strength: Strength; right: boolean }

export const ARC = ['Why this matters', 'Build it', 'The rule', 'Your turn', 'Walk it', 'On your own', 'Say it back']

/** How strong an answer is, from what help it took (BRD-05, BRD-06, BRD-15). */
export function strengthOf(firstTry: boolean, help: number, shown: boolean): Strength {
  if (shown) return 'weak'
  return firstTry && help === 0 ? 'strong' : 'medium'
}
/** The lesson's evidence in the shape the card's record keeps: each step is a different item, and only the unseen
 *  variant counts as done alone. */
export const asRecords = (card: string, ev: Evidence[]) =>
  ev.map((e) => ({ card, what: e.what, strength: e.strength, right: e.right, item: e.what === 'On your own' ? 'variant' : e.what === 'Say it back' ? 'sayback' : 'turn', unseenAlone: e.what === 'On your own' }))
/** What this lesson alone would do to a card with no other evidence (CARD-09: two strong passes, one unseen and alone). */
export function verdict(ev: Evidence[]) {
  const recs = asRecords('x', ev)
  if (meetsBar(recs.map((r) => ({ ...r, day: 0 })))) return 'proven' as const
  return ev.some((e) => e.right && e.strength !== 'weak') ? ('practising' as const) : ('unchanged' as const)
}

/** LOOP-29: where a missed opening check starts the lesson. Past the opener, at the first beat that builds the
 *  drawing: the student has seen the question, so they need the build, not the pitch. */
export function missStart(scene: { beats: { draw?: string[] }[] }) {
  return Math.max(0, scene.beats.findIndex((x) => x.draw?.length))
}

/** ECO-11: the named moment a lesson earns, shown as a stamp next to "+{points}". Stamps pay nothing extra.
 *  First try: the opening check or the first turn right, with no hints. Called it: the student claimed the card, then
 *  proved it (YOU-11). Level up: the card reached proven for the first time (ECO-09). Called it wins, then Level up,
 *  because the rarer moment is the one worth naming. */
export type Stamp = 'First try' | 'Called it' | 'Level up'
export function stampFor(ev: Evidence[], proven: boolean, claimedBefore: boolean, leveledUp = false): Stamp | null {
  if (proven && claimedBefore) return 'Called it'
  /* ECO-09: the card reached proven in this lesson for the first time. */
  if (leveledUp) return 'Level up'
  if (ev.some((e) => (e.what === 'Checked first' || e.what === 'Your turn') && e.strength === 'strong' && e.right)) return 'First try'
  return null
}
