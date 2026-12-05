/**
 * Today riff v1: one small valtio store. Every rule is a pure function of it (tested in state.test.ts), and every
 * change the student makes can be taken back.
 */
import { proxy } from 'valtio/vanilla'
import type { LiveToday } from './api'
import { CHANGES, DECK, EXAM_DECK, PACKS, TODOS, WARM, WEEK, stepFor, type Card, type Scenario, type Step, type Tier, type Todo } from './data'

export type Answer = 'right' | 'wrong' | 'unsure' | 'done' | 'later'
export type TodoState = 'open' | 'added' | 'skipped' | 'proven'
export type ChangeState = 'applied' | 'proposed' | 'approved' | 'declined' | 'undone'

export const today = proxy({
  scenario: 'normal' as Scenario,
  min: 10,
  alt: null as Step | null,
  sel: 'step',
  started: false,
  stepDone: false,
  deck: {} as Record<string, Answer>,
  picked: {} as Record<string, string>,
  todos: Object.fromEntries(TODOS.map((t) => [t.id, 'open'])) as Record<string, TodoState>,
  skipWhy: {} as Record<string, string>,
  own: [] as string[],
  changes: Object.fromEntries(CHANGES.map((c) => [c.id, c.tier])) as Record<string, ChangeState>,
  packs: Object.fromEntries(PACKS.map((p) => [p.tier, p.have >= p.need ? 'ready' : 'charging'])) as Record<Tier, 'charging' | 'ready' | 'open'>,
  examDate: null as string | null,
  why: null as string | null,
  slips: true,
  smallWeekend: false,
  habit: null as boolean | null,
  row: null as string | null,
  live: null as LiveToday | null,
})
export type TodayState = typeof today

/** The step for the minutes chosen, capped at 5 in a slammed week or after "Too hard". */
export function stepOf(s: Pick<TodayState, 'min' | 'alt' | 'scenario' | 'why'> & { live?: TodayState['live'] }): Step {
  if (s.alt) return s.alt
  /* live: /today's step (or its "no step today"), on the normal day; the dev bar's other days stay sample */
  const live = s.live?.data.step
  const cap = s.scenario === 'slammed' || s.why === 'Too hard' ? 5 : 30
  /* live.ts asks /today for the capped minutes; a block that still runs longer is started for the cap only */
  if (live && s.scenario === 'normal') return live.min > cap ? { ...live, min: cap } : live
  if (s.scenario === 'exam') return { id: 'sx', title: 'Revise Graphs for CS 210', why: 'Mid-sem on 14 Dec. Graphs is your shakiest topic on it.', rule: 'Exam week: revision only', min: Math.min(s.min, 30) }
  return stepFor(Math.min(s.min, cap))
}

/** The cards dealt today, in the arc's order. The step is always first. */
export function dealt(s: Pick<TodayState, 'scenario' | 'why'>): Card[] {
  if (s.scenario === 'comeback') return [WARM, ...DECK.slice(0, 2)]
  if (s.scenario === 'exam') return EXAM_DECK
  if (s.scenario === 'slammed') return DECK.slice(0, 3)
  return DECK
}

export const core = (s: Pick<TodayState, 'scenario' | 'why'>) => dealt(s).filter((c) => !c.optional)
export const cardDone = (s: Pick<TodayState, 'deck'>, id: string) => id in s.deck
/** The stop line: the step and every core card done. Plux stops asking after this (ECO-06). */
export const dayDone = (s: TodayState) => s.stepDone && core(s).every((c) => cardDone(s, c.id))
export const left = (s: TodayState) => core(s).filter((c) => !cardDone(s, c.id)).length + (s.stepDone ? 0 : 1)

/** Proof-days this week, counting today once the step is done. */
export const proofDays = (s: Pick<TodayState, 'stepDone'>) => WEEK.proofDays.length + (s.stepDone ? 1 : 0)
/** The proof object's numbers: live from GET /rewards (streak.this_week) when it answered, else the sample week.
 *  GAP: no route says WHICH days were proven, so live `days` is null and no day is filled. */
export function weekProof(s: Pick<TodayState, 'stepDone' | 'live'>): { n: number; target: number; days: number[] | null } {
  const w = s.live?.rewards?.streak?.this_week
  if (w && w.proof_days != null) return { n: w.proof_days, target: w.target ?? WEEK.target, days: null }
  return { n: proofDays(s), target: WEEK.target, days: WEEK.proofDays }
}
export const proofs = (s: TodayState) => WEEK.proofs + (s.stepDone ? 1 : 0) + Object.values(s.deck).filter((a) => a === 'right').length

export const openTodos = (s: TodayState): Todo[] => TODOS.filter((t) => s.todos[t.id] === 'open')
/** The live proposals still waiting, or null when the proposals route didn't answer (then the sample one stands in). */
export const liveAsks = (s: Pick<TodayState, 'live' | 'changes'>) =>
  s.live?.proposalsLive ? s.live.proposals.filter((p) => (s.changes[`live-${p.id}`] ?? 'proposed') === 'proposed') : null
/** GAP: the to-dos are sample (the to-dos router is off on this stack: todos_mode "off", and it has no list GET). */
export const waitingCount = (s: TodayState) => {
  const asks = liveAsks(s)
  return openTodos(s).length + (asks ? asks.length : s.changes['c-timed'] === 'proposed' ? 1 : 0)
}

/* ── actions ── */
export const act = {
  pick(id: string) { today.sel = id },
  time(min: number) { today.min = min; today.alt = null },
  alt(st: Step | null) { today.alt = st },
  start() { today.started = true },
  finish() { today.started = false; today.stepDone = true },
  answer(card: Card, option: string) {
    today.picked[card.id] = option
    today.deck[card.id] = option === 'Don’t know' ? 'unsure' : option === card.q?.right ? 'right' : 'wrong'
  },
  mark(id: string, a: Answer) { today.deck[id] = a },
  next() { today.sel = nextOpen(today) ?? 'step' },
  todo(id: string, st: TodoState, why?: string) { today.todos[id] = st; if (why) today.skipWhy[id] = why },
  addOwn(t: string) { if (t.trim()) today.own.push(t.trim()) },
  change(id: string, st: ChangeState) { today.changes[id] = st },
  openPack(t: Tier) { today.packs[t] = 'open' },
  scenario(sc: Scenario) {
    Object.assign(today, { scenario: sc, sel: sc === 'comeback' ? WARM.id : 'step', started: false, stepDone: false, deck: {}, picked: {}, why: null, alt: null, slips: true, min: sc === 'slammed' ? 5 : 10 })
  },
  why(w: string | null) { today.why = w },
}

/** The next card with no answer yet, the step first. */
export function nextOpen(s: TodayState): string | null {
  if (!s.stepDone && s.scenario !== 'comeback') return 'step'
  const c = dealt(s).find((c) => !cardDone(s, c.id) && !c.optional)
  if (c) return c.id
  if (!s.stepDone) return 'step'
  return null
}

/** A calendar file for the office-hours booking (REM-02). Built locally; nothing is sent anywhere. */
export function ics(title: string, start: string, end: string, where: string): string {
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Plux//Today//EN', 'BEGIN:VEVENT', `UID:${start}-plux`, `DTSTART:${start}`, `DTEND:${end}`, `SUMMARY:${title}`, `LOCATION:${where}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n')
}
