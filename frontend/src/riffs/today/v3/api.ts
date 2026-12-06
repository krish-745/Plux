import { ApiError, get, post, sid, liveOr, missed, noteHit, offAs } from '@/api/client'
import { DECK, stepFor, type Card, type Step, type Tier } from './data'
import { adaptDeck, dayLabels, adaptPacks, adaptTodos, liveExams, SKIP_REASON, weekCards, type RawCalendar, type RawDays, type RawDeck, type RawPack, type RawToday, type RawTodos } from './live'
import { applyLive, today } from './state'

export type TodayResponse = RawToday & { changes?: ChangeCard[]; day?: number; progress?: { heatmap?: { day: number; checks: number }[]; this_week?: { checks: number; topics: number } }; coverage?: unknown }
export type Nudge = { id: number; text?: string; status?: string }
/** One open proposal card, as GET /students/{sid}/proposals returns it (prototype/api/proposals.py card()). */
export type Proposal = {
  id: number; kind?: string; payload?: Record<string, unknown>; reason?: string; status?: string; tier?: number
  surprise_words?: string; preview?: { added?: string[]; removed?: string[]; moved?: string[]; week_changes?: number }
}

/** The words the Ask row shows for a LIVE proposal: what changes and why, from the card's own fields. */
export function proposalText(p: Proposal): { what: string; why: string } {
  const pv = p.preview ?? {}
  const pay = p.payload ?? {}
  const list = (xs?: string[]) => (xs ?? []).slice(0, 3).join(', ')
  const what =
    pv.added?.length ? `Add ${list(pv.added)}`
    : pv.removed?.length ? `Drop ${list(pv.removed)}`
    : pv.moved?.length ? `Move ${list(pv.moved)}`
    : p.kind === 'set_hours' && pay.hours_per_week != null ? `Plan ${String(pay.hours_per_week)} hours a week`
    : p.kind === 'change_goal' && pay.goal_id ? `Change your goal to ${String(pay.goal_id)}`
    : p.kind === 'reject_course' && pay.code ? `Drop ${String(pay.code)}`
    : p.kind === 'choose_option' && pay.choice ? `Take option ${String(pay.choice)}${pay.topic ? ` for ${String(pay.topic)}` : ''}`
    : p.kind === 'revert' ? `Put back an earlier change${pay.version != null ? ` (v${String(pay.version)})` : ''}`
    : (p.kind ?? 'A change to your plan').replace(/_/g, ' ')
  const why = [p.reason, p.surprise_words ? `Note: ${p.surprise_words}.` : ''].filter(Boolean).join(' ')
  return { what, why }
}

/** Kept for the sample path: the step as the screen drew it before the live adapters (live.ts). */
export function adaptToday(raw: TodayResponse, sample: { step: Step; cards: Card[] }) {
  const step = raw.step
  return {
    step: step ? { ...sample.step, title: step.topic_name ?? sample.step.title, why: step.reason_words ?? sample.step.why, min: step.minutes ?? sample.step.min } : sample.step,
    cards: sample.cards,
    summary: raw,
  }
}

export type PlanLogRow = { version: number; can_put_back?: boolean; what?: string; why?: string; who?: string; status?: string; day?: number | null }
export type ChangeCard = { version: number; text?: string; why?: string; trigger_words?: string; initial?: boolean }
export type LiveToday = Awaited<ReturnType<typeof loadToday>>

/* One to-do refresh at a time per student: a double mount (dev) or a quick reload shares the call instead of sending two. */
let refreshing: Promise<RawTodos> | null = null
const refreshTodos = (base: string) => (refreshing ??= post<RawTodos>(`${base}/todos/refresh`).finally(() => { refreshing = null }))

export async function loadToday(minutes = 30, sample: { step: Step; cards: Card[] } = { step: stepFor(10), cards: DECK }, keepMisses = false) {
  if (!keepMisses) missed.clear() // a new page load starts with a clean slate: the notice only speaks for this page's calls
  const student = sid()
  const base = `/api/students/${student}`
  /* A student with no plan yet gets /today's blocked answer (HTTP 200, the rule in words) while the plan's own routes
     fail. Then those failures are the same news, not a broken page: they come back empty, so the rule shows. */
  type Got<T> = { data: T; live: boolean }
  const settle = <T,>(label: string, load: () => Promise<T>, empty: T) =>
    liveOr(load, empty, label).then((r): { r: Got<T> } | { e: unknown; label: string; empty: T } => ({ r }), (e) => ({ e, label, empty }))
  const [todayR, ...rest] = await Promise.all([
    settle('today', () => get<TodayResponse>(`${base}/today?minutes=${minutes}`), {} as TodayResponse),
    settle('nudges', () => get<Nudge[]>(`${base}/nudges`), [] as Nudge[]),
    settle('proposals', () => get<Proposal[]>(`${base}/proposals`), [] as Proposal[]),
    settle('options', () => get<Record<string, unknown>>(`${base}/options`), {} as Record<string, unknown>),
    settle('deck', () => offAs(() => get<RawDeck>(`${base}/deck`), { status: 'disabled' }), {} as RawDeck),
    settle('todos', () => refreshTodos(base), {} as RawTodos),
    settle('packs', () => get<{ packs?: RawPack[] }>(`${base}/packs`), {} as { packs?: RawPack[] }),
    settle('plan/days', () => get<RawDays>(`${base}/plan/days`), {} as RawDays),
    settle('rewards', () => get<{ streak?: { this_week?: { proof_days: number; target: number } }; stop_line?: { budget_minutes?: number } }>(`${base}/rewards`), {} as { streak?: { this_week?: { proof_days: number; target: number } }; stop_line?: { budget_minutes?: number } }),
    settle('calendar', () => get<RawCalendar & { reminders?: { kind?: string; message?: string }[] }>(`/api/calendar/student/${student}`), {} as RawCalendar & { reminders?: { kind?: string; message?: string }[] }),
    settle('plan-log', () => get<{ entries?: PlanLogRow[] }>(`${base}/plan-log`), { entries: [] } as { entries?: PlanLogRow[] }),
  ] as const)
  if ('e' in todayR) throw todayR.e
  const blocked = !!todayR.r.data.error
  const got = <T,>(x: { r: Got<T> } | { e: unknown; label: string; empty: T }): Got<T> => {
    if ('r' in x) return x.r
    if (!blocked) throw x.e
    noteHit(x.label) // no plan yet: this route has nothing to say either
    return { data: x.empty, live: false }
  }
  const today = todayR.r
  const [nudges, proposals, options, deck, todos, packs, days, rewards, calendar, planLog] = [
    got(rest[0]), got(rest[1]), got(rest[2]), got(rest[3]), got(rest[4]), got(rest[5]), got(rest[6]), got(rest[7]), got(rest[8]), got(rest[9]),
  ] as const
  return {
    today: today.data, data: adaptToday(today.data, sample), nudges: nudges.data, proposals: proposals.data, options: options.data,
    /** the planner answered: from here on the screen shows its answers, and an empty answer is an empty section */
    reached: today.live,
    deck: { ...adaptDeck(deck.data), on: deck.live },
    todos: { cards: adaptTodos(todos.data), on: todos.live && todos.data.status === 'ready' },
    packs: { list: adaptPacks(packs.data), on: packs.live },
    week: { ...weekCards(days.data), labels: dayLabels(days.data), days: days.data.days ?? [], today: days.data.today, on: days.live },
    rewards: rewards.data.streak?.this_week ? { ...rewards.data.streak.this_week, stopMin: rewards.data.stop_line?.budget_minutes ?? 30 } : null,
    calendar: { exams: liveExams(calendar.data), reminders: calendar.data.reminders ?? [], days: calendar.data.days ?? [], on: calendar.live },
    log: planLog.data.entries ?? [],
    live: today.live || nudges.live || proposals.live || options.live || deck.live || todos.live || packs.live || days.live,
  }
}

/** Ask again for another amount of time (the 5, 10 or 30 minute pick) and put the answer in the store. */
export async function reloadToday(minutes = 30, keepMisses = false) {
  const live = await loadToday(minutes, undefined, keepMisses)
  if (!live.reached && today.live?.reached) return live // a failed reload keeps the day that loaded
  today.live = live
  applyLive(live)
  return live
}

let stepAsk = 0
/** Another amount of time: ask only for the step (never the whole page), and let the latest pick win. */
export async function reloadStep(minutes: number) {
  const mine = ++stepAsk
  const r = await liveOr(() => get<TodayResponse>(`/api/students/${sid()}/today?minutes=${minutes}`), {}, 'today')
  if (mine === stepAsk && r.live && today.live) today.live = { ...today.live, today: r.data }
}

export type DeckResult = { result: { correct: boolean }; reveal: { answer?: string | null; solution?: string | null; correct_index?: number | null }; deck: RawDeck }
/** Answers a live deck card with the index of the option picked. The server grades; the reply carries the right answer. */
export const answerCard = (questionId: string, day: number, response: number) =>
  post<DeckResult>(`/api/students/${sid()}/deck/answer`, { question_id: questionId, day, response })
export const todoAccept = (id: number) => post(`/api/students/${sid()}/todos/${id}/accept`)
export const todoSkip = (id: number, why: string) => post(`/api/students/${sid()}/todos/${id}/skip`, { reason: SKIP_REASON[why] ?? 'other' })
export const todoDone = (id: number) => post(`/api/students/${sid()}/todos/${id}/done`)
/** "Add to plan": the server records the topic through the plan's normal change path (a change-log row). */
export const addTopicToPlan = (topic: string) => post<{ changed: boolean; already?: boolean }>(`/api/students/${sid()}/plan/add`, { topic })
export const getPacks = () => get<{ packs?: RawPack[] }>(`/api/students/${sid()}/packs`)
export const openPackApi = (tier: Tier) => post(`/api/students/${sid()}/packs/${tier}/open`)
export const putBackVersion = (version: number) => post(`/api/students/${sid()}/plan-log/${version}/put-back`)

export const markNudge = (id: number, status: string) => post<{ ok: boolean }>(`/api/students/${sid()}/nudges/${id}/${status}`)
export const approveProposal = (id: number) => post(`/api/students/${sid()}/proposals/${id}/approve`)
export const declineProposal = (id: number, reason = 'something_else') => post(`/api/students/${sid()}/proposals/${id}/decline`, { reason })
/** The words a failed write shows: the server's own detail when it sent one. */
export function whyFailed(e: unknown): string {
  if (e instanceof ApiError) {
    let d: unknown = e.body
    try { d = (JSON.parse(e.body) as { detail?: unknown })?.detail ?? e.body } catch { /* plain text */ }
    const text = typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => (x as { msg?: string })?.msg).filter(Boolean).join('; ') : ''
    return `${e.status}${text ? `: ${text}` : ''}`
  }
  return 'the server didn’t answer'
}
/** Picks option A or B for a topic (POST /options/choose). Not for exam dates. */
export const chooseOption = (choice: 'A' | 'B', topic: string) => post(`/api/students/${sid()}/options/choose`, { choice, topic })

/* Start and "I'm done" are recorded as a session (POST /students/{sid}/sessions, behaviour.py): the same route the Board uses.
   It writes p1_sessions and a session_started / session_ended event; it never grades and never touches mastery. */
let session: string | null = null
const newSession = () => `today-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
export async function startSession(minutes: number) {
  session = newSession()
  await post(`/api/students/${sid()}/sessions`, { session, planned_minutes: minutes })
}
export async function endSession() {
  const s = session ?? newSession()
  session = null
  await post(`/api/students/${sid()}/sessions`, { session: s, ended: true })
}
