/**
 * What Today remembers for the session: the deck's answers, the week, the to-dos and the comeback. Sample data, not
 * persisted. Mutate like a plain object; components read it with useTrack(today).
 */
import { proxy } from 'valtio/vanilla'
import { journey } from '@/base/journey'
import { phaseOn } from '../calendar'
import { log } from '../log'
import { deckFor, todosFor, type DeckCard } from './rules'

export interface Said { pick: string; right: boolean; sure?: string }
export const today = proxy({
  /** deck card id → what the student did with it */
  said: {} as Record<string, Said>,
  /** "Later" in the deck, "Not now" on the question */
  later: [] as string[],
  /** teach-backs written */
  wrote: {} as Record<string, string>,
  /** Mon to Sun; day 0 is a Thursday, so Monday and Tuesday are kept and Wednesday wasn't */
  days: [true, true, false, false, false, false, false],
  target: 4,
  /** proofs earned this week before today */
  proofsBefore: 4,
  pointsToday: 0,
  proofsToday: 0,
  stepDone: false,
  /** comeback: days away and the student's usual long gap */
  away: 0,
  longGap: 1,
  warmed: false,
  whyAsked: null as number | null,
  why: '',
  comebacks: 0,
  /** to-do id → state */
  todos: {} as Record<string, 'accepted' | 'skipped'>,
  skipWhy: {} as Record<string, string>,
  /** Keep going, after the stop line */
  keepGoing: false
})

export const todayIndex = () => (((log.today % 7) + 7 + 3) % 7) // Mon = 0; day 0 is a Thursday
export const deckToday = (): DeckCard[] => deckFor({ persona: journey.personaId, day: log.today, examWeek: phaseOn(log.today) === 'exam' })
export const deckLeft = () => deckToday().filter((c) => !today.said[c.id] && !today.later.includes(c.id) && !today.wrote[c.id]).length
export const openTodos = () => todosFor(journey.personaId).filter((t) => !today.todos[t.id])

/** A right answer counts: the day becomes a proof-day and the week's number goes up (R-035: one check is enough). */
export function record(card: DeckCard, s: Said) {
  today.said[card.id] = s
  if (s.right) {
    today.proofsToday += 1
    today.pointsToday += 10
    today.days[todayIndex()] = true
  }
}
export const proofsThisWeek = () => today.proofsBefore + today.proofsToday

export function resetToday() {
  Object.assign(today, { said: {}, later: [], wrote: {}, days: [true, true, false, false, false, false, false], target: 4, proofsBefore: 4, pointsToday: 0, proofsToday: 0, stepDone: false, away: 0, longGap: 1, warmed: false, whyAsked: null, why: '', comebacks: 0, todos: {}, skipWhy: {}, keepGoing: false })
}
