/**
 * Loading Today's live data, in one place: the first load, the reload after a write, and the minutes picker.
 * A request counter drops answers that arrive after a newer one, and the step is asked for again when the minutes
 * moved while a load was in flight.
 */
import { fetchStep, loadToday } from './api'
import { act, today } from './state'

/** The minutes /today is asked for: the picked minutes, capped at 5 after "Too hard" or in a slammed week (as stepOf). */
export const askMinutes = () => (today.scenario === 'slammed' || today.why === 'Too hard' ? Math.min(today.min, 5) : today.min)

let seq = 0

/**
 * Loads Today. `first`: the page's opening load, shown whatever answered (liveOr keeps the sample for what didn't).
 * Otherwise a reload after a write: shown only when the proposals route answered, so a failed reload never brings
 * the sample ask back over a live screen.
 */
export async function reloadToday({ first = false } = {}): Promise<void> {
  const n = ++seq
  const asked = askMinutes()
  const next = await loadToday(undefined, asked)
  if (n !== seq) return // a newer load started after this one: its answer wins
  if (!first && !next.proposalsLive) return
  today.live = next
  if (askMinutes() !== asked) await syncStep()
}

/** Asks /today for the current minutes and shows its step, unless the minutes move again or Today reloads meanwhile. */
export async function syncStep(): Promise<void> {
  const live = today.live
  if (!live || live.data.step === undefined || today.scenario !== 'normal') return
  const asked = askMinutes()
  const st = await fetchStep(asked)
  if (st && askMinutes() === asked && today.live === live) live.data.step = st
}

/** The 5 / 10 / 30 picker. Before the first load lands there's nothing to refetch: reloadToday checks the minutes then. */
export function pickMinutes(min: number): void {
  act.time(min)
  void syncStep()
}

/** "What got in the way?": "Too hard" caps the step at 5 minutes, so the live step is asked for again. */
export function pickWhy(w: string | null): void {
  act.why(w)
  void syncStep()
}
