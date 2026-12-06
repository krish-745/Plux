/**
 * Today riff v1: one small valtio store. Every rule is a pure function of it (tested in state.test.ts), and every
 * change the student makes can be taken back.
 */
import { proxy } from 'valtio/vanilla'
import { activeSkills, findSkill, type Skill } from '@/base/journey'
import type { LiveToday } from './api'
import { adaptPacks, liveAlts, liveStep, proofWeek, todoStatus, type RawPack } from './live'
import { addTopicToPlan, answerCard, endSession, getPacks, openPackApi, reloadToday, startSession, todoAccept, todoDone, todoSkip } from './api'
import { ApiError, chosenSid, strictLive } from '@/api/client'
import { emitPlanChanged } from '@/base/planChanged'
import { mistakeFor, pullMistakes, saveItemMistake } from '@/mvp/notebook'
import { ALTS, CHANGES, DECK, EXAM_DECK, PACKS, TODOS, WARM, WEEK, stepFor, type Card, type Scenario, type Step, type Tier, type Todo } from './data'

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
  /** the live cards' verdicts, once the server has graded them */
  verdict: {} as Record<string, { right: string; says: string }>,
  live: null as LiveToday | null,
  /** NB-07: the student's saved mistakes on skills that are due today, each dealt just before that skill's fresh question. */
  reminders: [] as Card[],
})
export type TodayState = typeof today

/** The step for the minutes chosen, capped at 5 in a slammed week or after "Too hard". */
type Liveable = { live?: LiveToday | null; scenario: Scenario }
/** The planner has answered, so the screen shows its answers (an empty one stays empty). The demo days (the dev bar) stay sample. */
export const liveOn = (s: Liveable): s is Liveable & { live: LiveToday } => !!s.live?.reached && s.scenario === 'normal'
/** Nothing open today: a holiday, or every check done. The step then has no minutes and nothing to start. */
export const NO_STEP: Step = { id: 'none', title: 'Nothing to start today', why: '', rule: 'Nothing open', min: 0 }
/** The other ways in, from the planner's own alternatives; the sample ones only while the backend is away. */
export const altsOf = (s: Liveable): Step[] => (liveOn(s) ? liveAlts(s.live.today) : ALTS)
export const stepNone = (s: Liveable) => liveOn(s) && !liveStep(s.live.today)
/** Nothing at all today: no step and no core card (no plan yet, a goal with nothing mapped, an empty deck). The page
 *  then says why, never "That's today" as if something was done. */
export const emptyDay = (s: Liveable & { why?: string | null; reminders?: Card[] }) => stepNone(s) && !core({ why: null, ...s }).length

export function stepOf(s: Pick<TodayState, 'min' | 'alt' | 'scenario' | 'why'> & { live?: LiveToday | null }): Step {
  if (s.alt) return s.alt
  if (liveOn(s)) return liveStep(s.live.today) ?? NO_STEP
  if (s.scenario === 'exam') return { id: 'sx', title: 'Revise Graphs for CS 210', why: 'Mid-sem on 14 Dec. Graphs is your shakiest topic on it.', rule: 'Exam week: revision only', min: Math.min(s.min, 30) }
  const cap = s.scenario === 'slammed' || s.why === 'Too hard' ? 5 : 30
  return stepFor(Math.min(s.min, cap))
}

/** The cards dealt today, in the arc's order. The step is always first. */
export function dealt(s: Pick<TodayState, 'scenario' | 'why'> & { live?: LiveToday | null; reminders?: Card[] }): Card[] {
  const cards = dealtBase(s)
  const rs = s.reminders ?? []
  return rs.length ? cards.flatMap((c) => [...rs.filter((r) => r.before === c.id), c]) : cards
}
const dealtBase = (s: Pick<TodayState, 'scenario' | 'why'> & { live?: LiveToday | null }): Card[] => {
  if (liveOn(s)) return s.live.deck.cards
  if (s.scenario === 'comeback') return [WARM, ...DECK.slice(0, 2)]
  if (s.scenario === 'exam') return EXAM_DECK
  if (s.scenario === 'slammed') return DECK.slice(0, 3)
  return DECK
}

export const core = (s: Pick<TodayState, 'scenario' | 'why'> & { live?: LiveToday | null; reminders?: Card[] }) => dealt(s).filter((c) => !c.optional)
export const cardDone = (s: Pick<TodayState, 'deck'>, id: string) => id in s.deck
/** The stop line: the step and every core card done. Plux stops asking after this (ECO-06). */
export const dayDone = (s: TodayState) => (s.stepDone || stepNone(s)) && core(s).every((c) => cardDone(s, c.id))
export const left = (s: TodayState) => core(s).filter((c) => !cardDone(s, c.id)).length + (s.stepDone || stepNone(s) ? 0 : 1)

/** Proof-days this week, counting today once the step is done. */
export const proofDays = (s: Pick<TodayState, 'stepDone'> & { live?: LiveToday | null; scenario?: Scenario }) =>
  s.live?.reached && (s.scenario ?? 'normal') === 'normal' ? proofWeek(s.live.today.progress, s.live.today.day, s.live.week.todayIdx).length : WEEK.proofDays.length + (s.stepDone ? 1 : 0)
export const proofs = (s: TodayState) =>
  liveOn(s) ? (s.live.today.progress?.this_week?.checks ?? 0) : WEEK.proofs + (s.stepDone ? 1 : 0) + Object.values(s.deck).filter((a) => a === 'right').length

/** The packs and their charge from the proof-days (live: empty when /packs failed, never the sample's), or the
 *  sample's while the backend is away on a demo. */
export const packsOf = (s: Liveable) => (liveOn(s) ? s.live.packs.list : PACKS)

/**
 * May this page show sample data? Only on a demo: no strict live mode and nobody chose a student. A real student (a
 * ?sid, or the one onboarding saved) or a strict build sees a loading line, then their own day or "Couldn't load".
 */
export const samplesOk = () => !strictLive() && !chosenSid()
/** The first load's state, for the gate on Today (Today.tsx). */
export const load = proxy({ state: 'loading' as 'loading' | 'failed' | 'done' })
/** The page waits behind the gate: a real student whose day hasn't loaded (or failed). The dev sheet's demo days don't. */
export const gated = (s: Liveable) => s.scenario === 'normal' && !liveOn(s) && !samplesOk()

/** The to-dos the planner offered (live), or the sample's while the backend is away. */
export const todosOf = (s: Liveable): Todo[] => (liveOn(s) ? s.live.todos.cards : TODOS)
export const openTodos = (s: TodayState): Todo[] => todosOf(s).filter((t) => s.todos[t.id] === 'open')
/** The question Plux has open: the first live proposal, or (backend away) the sample's. */
export const askOpen = (s: TodayState) => (liveOn(s) ? !!s.live.proposals[0] && (s.changes[`live-${s.live.proposals[0].id}`] ?? 'proposed') === 'proposed' : s.changes['c-timed'] === 'proposed')
export const waitingCount = (s: TodayState) => openTodos(s).length + (askOpen(s) ? 1 : 0)

/** The skill a pack reveals: live, the step's topic, else the first due refresh in the deck; the sample's first card only while the backend is away. */
export function packSkill(s: Liveable & Pick<TodayState, 'min' | 'alt' | 'why'>, word = 'A new card'): Skill | undefined {
  if (!liveOn(s)) return activeSkills()[0]
  const st = stepOf(s)
  const c = dealt(s).find((x) => x.topic && x.kind === 'recall') ?? dealt(s).find((x) => x.topic)
  const id = st.topic ?? c?.topic
  const t = st.topic ? st.title : c?.title ?? word
  const known = id ? findSkill(id) : undefined
  return known ?? { id: id ?? 'pack', t, art: 'stack', weight: 'core', proof: 'practising', ev: '', courses: [] }
}

/** The Board for a topic, the way /mvp's Today opened it (#board/<card>); no topic opens the Board's own list. */
export const boardHref = (topic?: string) => `/mvp#board${topic ? `/${encodeURIComponent(topic)}` : ''}`

/* ── actions ── */
export const act = {
  pick(id: string) { today.sel = id },
  time(min: number) { today.min = min; today.alt = null },
  alt(st: Step | null) { today.alt = st },
  start() {
    today.started = true
    if (liveOn(today)) void startSession(stepOf(today).min).catch(() => say('Couldn’t log the start on the server. Your plan is unchanged.'))
  },
  finish() {
    today.started = false
    today.stepDone = true
    if (liveOn(today)) void endSession().catch(() => say('Couldn’t log that on the server. Try “I’m done” again later.'))
  },
  answer(card: Card, option: string) {
    if (card.live && option !== 'Don’t know') return answerLive(card, option)
    today.picked[card.id] = option
    today.deck[card.id] = option === 'Don’t know' ? 'unsure' : option === card.q?.right ? 'right' : 'wrong'
    if (today.deck[card.id] === 'wrong') saveMiss(card, option, card.q?.right ?? '', card.q?.says ?? '')
  },
  mark(id: string, a: Answer) { today.deck[id] = a },
  /** "Add to plan" on a card that names a topic: the server records it; a refusal puts the card back and says so. */
  addToPlan(card: Card) {
    today.deck[card.id] = 'done'
    if (card.topic && liveOn(today)) void liveAdd(card)
  },
  next() { today.sel = nextOpen(today) ?? 'step' },
  todo(id: string, st: TodoState, why?: string) {
    today.todos[id] = st
    if (why) today.skipWhy[id] = why
    const t = todosOf(today).find((x) => x.id === id)
    if (t?.liveId && liveOn(today)) void liveTodo(t.liveId, id, st, why)
  },
  addOwn(t: string) { if (t.trim()) today.own.push(t.trim()) },
  change(id: string, st: ChangeState) { today.changes[id] = st },
  openPack(t: Tier) {
    today.packs[t] = 'open'
    if (liveOn(today)) void openLive(t)
  },
  scenario(sc: Scenario) {
    armedFor = null
    Object.assign(today, { reminders: [], scenario: sc, sel: sc === 'comeback' ? WARM.id : 'step', started: false, stepDone: false, deck: {}, picked: {}, why: null, alt: null, slips: true, min: sc === 'slammed' ? 5 : 10 })
  },
  why(w: string | null) { today.why = w },
}

/**
 * NB-07: when a skill is due (a recall card), the student's own saved mistake on it comes first, as a reminder, and then
 * the fresh question for the actual check. Armed once when the deck is dealt, so a mistake saved today does not
 * reshuffle today's deck. No second schedule: the card being dealt is the engine's "due".
 */
let armedFor: string | null = null
export function armReminders(force = false) {
  const key = `${today.scenario}-${today.live?.deck.day ?? 'sample'}`
  if (!force && armedFor === key) return
  armedFor = key
  today.reminders = dealtBase(today).flatMap<Card>((c) => {
    if (c.kind !== 'recall' || !c.q) return []
    const m = mistakeFor(c.skill ?? c.id)
    if (!m?.ask) return []
    const right = m.ask.options[m.ask.right] ?? ''
    return [{ id: `rm-${c.skill ?? c.id}`, kind: 'recall', title: c.title, line: 'The one you saved after missing it. Then a fresh one.', q: { ask: m.text, options: [...m.ask.options, 'Don’t know'], right, says: m.says ?? '' }, before: c.id }]
  })
}

/** NB-04: a wrong pick is saved as a question block (item, your answer, the right one, the worked solution if any). */
function saveMiss(card: Card, yours: string, right: string, says: string) {
  if (!card.q || card.id.startsWith('rm-')) return
  saveItemMistake({ item: card.live?.questionId ?? card.id, skill: card.skill ?? card.id, text: card.q.ask, yours, right, options: card.q.options, says })
}

/** The next card with no answer yet, the step first. */
export function nextOpen(s: TodayState): string | null {
  if (!s.stepDone && !stepNone(s) && s.scenario !== 'comeback') return 'step'
  const c = dealt(s).find((c) => !cardDone(s, c.id) && !c.optional)
  if (c) return c.id
  if (!s.stepDone && !stepNone(s)) return 'step'
  return null
}

/** A calendar file for the office-hours booking (REM-02). Built locally; nothing is sent anywhere. */
export function ics(title: string, start: string, end: string, where: string): string {
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Plux//Today//EN', 'BEGIN:VEVENT', `UID:${start}-plux`, `DTSTART:${start}`, `DTEND:${end}`, `SUMMARY:${title}`, `LOCATION:${where}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n')
}

/** A short notice on screen (loaded when needed, so the rules above stay free of the glass layer). */
const say = (m: string, description?: string) => void import('@/base/glass').then((g) => g.toast(m, description ? { description } : undefined))

/** A live pack: the server records the open and answers with the new charge and what the pack holds. A refusal (409:
 *  still charging, or already opened today) means the shelf was stale, so /packs is read again and the slot shows the
 *  server's charge, never a guessed "ready". */
async function openLive(t: Tier) {
  try {
    const r = (await openPackApi(t)) as { packs?: RawPack[] }
    const p = r.packs?.find((x) => x.tier === t)
    if (today.live && r.packs) today.live = { ...today.live, packs: { list: adaptPacks(r), on: true } }
    say(`${p?.word ?? t} pack opened and counted`, 'Its prizes aren’t handed out yet, so nothing was added to your account.')
  } catch (e) {
    const stale = e instanceof ApiError && e.status === 409
    try {
      const r = await getPacks()
      const p = r.packs?.find((x) => x.tier === t)
      if (today.live) today.live = { ...today.live, packs: { list: adaptPacks(r), on: true } }
      today.packs[t] = p && p.have >= p.need ? 'ready' : 'charging'
    } catch {
      today.packs[t] = 'charging'
    }
    say(stale ? 'That pack isn’t ready to open.' : 'Couldn’t open the pack. Try again.')
  }
}

/** A live card: the server grades the pick; the reply carries the right answer and its worked solution. */
async function answerLive(card: Card, option: string) {
  const live = today.live
  if (!live || !card.live || live.deck.day === null) return
  today.picked[card.id] = option
  try {
    const r = await answerCard(card.live.questionId, live.deck.day, card.q!.options.indexOf(option))
    const i = r.reveal.correct_index
    today.verdict[card.id] = { right: (i != null ? card.q!.options[i] : '') ?? '', says: r.reveal.solution ?? '' }
    today.deck[card.id] = r.result.correct ? 'right' : 'wrong'
    if (!r.result.correct) saveMiss(card, option, today.verdict[card.id]!.right, today.verdict[card.id]!.says)
  } catch {
    delete today.picked[card.id]
    say('Couldn’t save that answer. Try again.')
  }
}

/** Add a card's topic to the plan on the server. A failure puts the card back open and says why. */
async function liveAdd(card: Card) {
  try {
    await addTopicToPlan(card.topic!)
    emitPlanChanged({ from: 'today' })
    void reloadToday(today.min).catch(() => {})
  } catch {
    delete today.deck[card.id]
    say('Couldn’t add that to your plan. Nothing changed. Try again.')
  }
}

/** A live to-do: take it on, skip it or finish it. A refused move (the plan moved on) puts the row back. */
async function liveTodo(liveId: number, id: string, st: TodoState, why?: string) {
  try {
    if (st === 'added') { await todoAccept(liveId); emitPlanChanged({ from: 'today' }) }
    else if (st === 'skipped') await todoSkip(liveId, why ?? 'Something else')
    else if (st === 'proven') await todoDone(liveId)
  } catch {
    today.todos[id] = 'open'
    say('That to-do has changed. Refresh and try again.')
  }
}

/** Put what the server already knows into the store: answered cards, the to-dos' states, the packs. */
export function applyLive(live: LiveToday) {
  armReminders()
  /* NB-07 across devices: read the server's saved questions once per deck, then deal again with them merged in. */
  void pullMistakes(`${today.scenario}-${live.deck.day ?? 'sample'}`).then((got) => { if (got) armReminders(true) })
  for (const [id, a] of Object.entries(live.deck.answered)) if (!(id in today.deck)) today.deck[id] = a
  for (const c of live.todos.cards) if (!(c.id in today.todos) || today.todos[c.id] === 'open') today.todos[c.id] = todoStatus(c.liveStatus)
  for (const p of live.packs.list) if (today.packs[p.tier] !== 'open') today.packs[p.tier] = p.have >= p.need ? 'ready' : 'charging'
}
