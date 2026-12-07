/**
 * Plan riff v3: the adapters from the backend's answers to the shapes the screens draw (Day, Version, Term, Goal).
 * Pure: no fetch, no store. A live answer that is empty stays empty; the sample only shows while the backend is away.
 */
import type { By, Day, ProofState, SessKind, Term, Version } from './data'
import { SET } from '@/base/cards/set'
import type { Detail } from '@/base/cards'
import { setCards, type RawModelTopic } from '@/riffs/cards/v2/live'

export type RawSession = { id: string; t: string; course: string; m: number; kind: SessKind; at?: string; card?: string; card_id?: string | null }
export type RawDay = { on: string; d: string; date: string; label: { word: string; kind: 'event' | 'exam' | 'holiday' } | null; busy: string | RawBusy | null; kept_free?: RawBusy | null; sessions: RawSession[]; free_windows?: { from: string; minutes: number }[] }
export type RawPlanDays = { now?: string; version?: number; today?: string; budget_minutes?: number; minutes?: number; planned_minutes?: number; exam_week?: boolean; schedule_status?: string; days?: RawDay[]; unscheduled?: { topic: string; name: string }[] }
export type RawTerm = { n: string; term: number; state: 'done' | 'now' | 'ahead'; spi: number | null; credits: number; courses: { code: string; t: string; kind: 'Compulsory' | 'Elective' | 'Slot' }[] }
export type RawDegree = { cpi?: number | null; target?: { cpi: number | null; cpi_source?: string | null; credits?: number }; credits_done?: number; credits_planned_ahead?: number; current_semester?: number; terms?: RawTerm[] }
/** One goal from GET /goals/overview. `proven`/`of` count skills and already include the ones outside the student's
 *  courses, which `outside_proven`/`outside_of` break out (optional: older servers don't send them). */
export type RawGoal = { id: string; name: string; lead: boolean; own: boolean; ready: number; proven: number; of: number; mapped: boolean; plan_mode: string; outside_proven?: number; outside_of?: number }
export type RawGoals = { goal_id?: string; goals?: RawGoal[] }
export type RawLogEntry = {
  version: number; day?: number | null; who?: string; origin?: string; kind?: string; what?: string; why?: string; effects?: string[]
  status?: string; can_put_back?: boolean; why_not?: string | null; objection?: string | null
  change?: { initial?: boolean; named?: { added?: { id?: string; name: string }[]; removed?: { name: string }[]; inserted?: { name: string }[]; pruned?: { name: string }[] } }
}

/** A day the student keeps free (calendar_busy): on /plan/days as `busy`, and on GET /api/calendar/student/{sid} as busy[]. */
export type RawBusy = { on?: string; label?: string | null; word?: string | null; minutes_free?: number | null }
const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
const WEEKDAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

/** The planner's week runs Monday to Sunday. The screen rolls it from today: today first, then the days after it, then
 *  the days already gone, moved on a week (same weekday, date + 7) so the next six days always show. A moved day has
 *  no sessions yet (the planner hasn't planned past this Sunday) and keeps only its timetable, not last week's events.
 *  A kept-free day ("a hackathon on Saturday") comes from the day's own `busy`, else the calendar's busy list (`kept`),
 *  and reads as its label ("Hackathon"), not as an empty, free day. */
export const liveDays = (raw: RawPlanDays | undefined, kept: RawBusy[] = []): Day[] => {
  const ds = (raw?.days ?? []).map((d) => {
    const b = d.kept_free ?? (d.busy && typeof d.busy === 'object' ? d.busy : kept.find((x) => x.on === d.on))
    return {
      on: d.on, d: d.d, date: d.date, label: d.label ?? undefined, busy: typeof d.busy === 'string' ? d.busy : undefined, sessions: d.sessions,
      ...(b ? { kept: { label: (b.word ?? '').trim() || capital((b.label ?? '').trim() || 'Busy'), free: Math.max(0, b.minutes_free ?? 0) } } : {}),
    }
  })
  const t = ds.findIndex((d) => d.d === 'Today' || (!!raw?.today && d.on === raw.today))
  const strip = ({ on: _on, ...d }: (typeof ds)[number]): Day => d
  if (t <= 0) return ds.map(strip)
  const ahead = ds.slice(0, t).map((d): Day => {
    const at = new Date(`${d.on}T00:00:00Z`)
    at.setUTCDate(at.getUTCDate() + 7)
    return { d: WEEKDAY[at.getUTCDay()]!, date: String(at.getUTCDate()), busy: d.busy, sessions: [], ahead: true }
  })
  return [...ds.slice(t).map(strip), ...ahead]
}

const BY: Record<string, By> = { student_ui: 'You', student_chat: 'You', professor: 'Plux', evidence: 'Plux', admin: 'Institute', system: 'Plux' }
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
/** The log keeps days on the student's own clock. With the calendar's today and the clock's day now, a log day is a
 *  date on the student's calendar ("Wed 21 Oct"); null when either is missing. */
export const logDate = (today: string | null | undefined, clock: number | null | undefined) => {
  if (!today || clock == null || !/^\d{4}-\d{2}-\d{2}$/.test(today)) return null
  const [y, m, d] = today.split('-').map(Number)
  return (day: number) => {
    const t = new Date(Date.UTC(y!, m! - 1, d! + Math.floor(day) - Math.floor(clock)))
    return `${WD[t.getUTCDay()]} ${t.getUTCDate()} ${MO[t.getUTCMonth()]}`
  }
}
type DateOf = ((day: number) => string) | null
/** A date when the log has a day (or "Day 12" without a calendar); a first plan with no day is "At the start". */
const WHEN = (day: number | null | undefined, first: boolean, dateOf: DateOf) =>
  day == null ? (first ? 'At the start' : 'Earlier') : dateOf ? dateOf(day) : `Day ${Math.floor(day)}`

/** `first`: the courses a first plan was built with (init entries), drawn by term instead of as before → after moves. */
export type LiveVersion = Version & { canPutBack: boolean; whyNot: string | null; putBack: boolean; objection: string | null; first?: { id?: string; name: string }[] }

/** A plan-log entry as a version card: what it did, why, who, and what moved (named, from the change's own diff). */
export function liveVersion(e: RawLogEntry, dateOf: DateOf = null): LiveVersion {
  const n = e.change?.named
  /* a first plan adds every course at once: nothing was "not on the plan" before it, so it has no moves */
  const first = e.kind === 'init' || e.change?.initial === true
  const moved: Version['moved'] = first ? [] : [
    ...(n?.added ?? []).map((x) => ({ t: x.name, kind: 'added' as const })),
    ...(n?.removed ?? []).map((x) => ({ t: x.name, kind: 'removed' as const })),
    ...(n?.inserted ?? []).map((x) => ({ t: x.name, kind: 'added' as const, to: 'This week' })),
    ...(n?.pruned ?? []).map((x) => ({ t: x.name, kind: 'removed' as const })),
  ]
  return {
    v: e.version, when: WHEN(e.day, first, dateOf), why: e.what || e.why || `Version ${e.version}`, by: BY[e.origin ?? ''] ?? 'You', source: e.who ?? '', moved,
    /* the first plan's course list is drawn by term (first), so its "31 courses added: …" line isn't repeated */
    slipped: (e.effects ?? []).filter((x) => !(first && /^\d+ courses? added/.test(x))), tier: 'applied',
    canPutBack: e.can_put_back === true, whyNot: e.why_not ?? null, putBack: e.status === 'put_back', objection: e.objection ?? null,
    ...(first ? { first: n?.added ?? [] } : {}),
  }
}
/** Oldest first, like the sample. */
export const liveVersions = (entries: RawLogEntry[] | undefined, dateOf: DateOf = null): LiveVersion[] => [...(entries ?? [])].sort((a, b) => a.version - b.version).map((e) => liveVersion(e, dateOf))

export const liveTerms = (raw: RawDegree | undefined): Term[] =>
  (raw?.terms ?? []).map((t) => ({ n: t.n, state: t.state, spi: t.spi ?? undefined, credits: t.credits, courses: t.courses, cards: [] }))

export type RawBlock = { topic?: string; topic_name?: string; minutes?: number; done?: boolean; card_id?: string | null }
export type RawTopic = {
  topic: string; name?: string; state: ProofState; for_goal?: boolean; outside?: boolean
  /** the skill card the topic feeds (a set id), when it feeds one */
  card?: string | null
  /** where its proof comes from, in words: "you said intermediate", "from your diagnostic, 1 Nov 2026",
   *  "You said intermediate; your diagnostic on 29 Nov showed 72%" */
  evidence_source?: string | null; diagnostic_pct?: number | null; claim_level?: string | null
  progress?: { checks?: number; checks_needed?: number; evidence?: string } | null
}
/** One card of the student's own: a topic, its name and where its proof stands. `card` is the skill card it feeds;
 *  `topic` is the topic's own name when the card stands for several; `evidence`, `checks` and `when` are its notes. */
export type LiveCardData = {
  id: string; t: string; state: ProofState; minutes?: number; done?: boolean; forGoal?: boolean
  card?: string; topic?: string; topicId?: string; evidence?: string; checks?: [number, number]; when?: string
  /** no skill card: drawn as this task kind's card (its kind art), never a blank skill frame */
  task?: 'step' | 'quest' | 'recap'
}

/** This week's blocks in plan order as a trail, each with its topic's proof state from the model. `here` is the first block not done (the last when all are). */
export function liveTrail(blocks: RawBlock[] | undefined, topics: RawTopic[] | undefined, max = 6): { cards: LiveCardData[]; here: number } {
  const st = new Map((topics ?? []).map((t) => [t.topic, t.state]))
  const all: LiveCardData[] = (blocks ?? []).filter((b) => b.topic).map((b) => ({ id: b.topic!, t: b.topic_name ?? b.topic!, state: st.get(b.topic!) ?? 'not_started', minutes: b.minutes, done: !!b.done }))
  const first = all.findIndex((c) => !c.done)
  const h = first < 0 ? Math.max(0, all.length - 1) : first
  const start = Math.max(0, Math.min(h - 2, all.length - max))
  return { cards: all.slice(start, start + max), here: h - start }
}

/** Every topic card the model holds for the student, as the deck draws them. */
/** One face in Every card: a skill card holding the topics that feed it, or a course's topics that feed no card (a class-recap face). */
export type DeckFace = LiveCardData & { n: number; proven: number; detail?: Detail; group: 'goal' | 'outside' | 'other' | 'course' }
/**
 * The student's cards, grouped the way the Cards page groups them (setCards): one face per skill card, its topics
 * counted on it; topics with no card gathered by their course (from /plan/semester feeds) under a task face, never a blank one.
 * `cards` and `proven` count skill cards only, the same numbers the Cards page shows.
 */
export function liveSetDeck(topics: RawTopic[] | undefined, courses?: { name: string; feeds?: string[] }[]): { faces: DeckFace[]; cards: number; proven: number; loose: number } {
  const { cards, loose } = setCards(topics as RawModelTopic[] | undefined)
  const isProven = (s: ProofState) => s === 'proven'
  const faces: DeckFace[] = cards.map((c) => ({
    id: c.id, card: c.id, t: c.t, state: c.state, forGoal: c.group === 'goal', group: c.group, n: c.topics.length,
    proven: c.topics.filter((x) => isProven(x.state)).length, detail: c.detail,
  }))
  const course = new Map<string, string>()
  for (const c of courses ?? []) for (const f of c.feeds ?? []) course.set(f.toLowerCase(), c.name)
  const by = new Map<string, typeof loose>()
  for (const t of loose) {
    const k = course.get(t.t.toLowerCase()) ?? 'Other topics'
    by.set(k, [...(by.get(k) ?? []), t])
  }
  for (const [k, list] of by) {
    const best = list.reduce((a, b) => (RANK[b.state] > RANK[a.state] ? b : a))
    faces.push({ id: `course-${k}`, t: k, task: 'recap', group: 'course', state: best.state, forGoal: list.some((x) => x.group === 'goal'), n: list.length, proven: list.filter((x) => isProven(x.state)).length })
  }
  return { faces, cards: cards.length, proven: cards.filter((c) => c.proof === 'proven' || c.proof === 'advanced').length, loose: loose.length }
}

export const liveDeck = (topics: RawTopic[] | undefined): LiveCardData[] =>
  (topics ?? []).map((t) => ({ id: t.topic, t: t.name ?? t.topic, state: t.state, forGoal: !!t.for_goal }))

const RANK: Record<ProofState, number> = { not_started: 0, you_said_so: 1, review_due: 2, practising: 3, proven: 4 }
const cap = (x: string) => (x ? x[0]!.toUpperCase() + x.slice(1) : x)
/** The day a topic is planned this week, from /plan/days: "Thu 22", "Today". */
function dayOf(days: RawPlanDays | undefined, topic: string): string | undefined {
  const d = days?.days?.find((x) => x.sessions.some((s) => s.card === topic))
  return d ? (d.d === 'Today' ? 'Today' : `${d.d} ${d.date.replace(/^\D+\s*/, '')}`.trim()) : undefined
}
/** "you said" + "intermediate" → "You said intermediate"; a sentence that already says more stays as it is. */
export const evidenceWords = (t: Pick<RawTopic, 'evidence_source' | 'claim_level'>) => {
  const e = (t.evidence_source ?? '').trim()
  if (!e) return undefined
  return cap(/^you said$/i.test(e) && t.claim_level ? `${e} ${t.claim_level}` : e)
}
const asCard = (t: RawTopic, extra: Partial<LiveCardData> = {}): LiveCardData => ({
  id: t.card!, card: t.card!, t: SET.find((k) => k.id === t.card)?.name ?? t.name ?? t.topic, topic: t.name ?? t.topic, topicId: t.topic, state: t.state, forGoal: !!t.for_goal,
  evidence: evidenceWords(t),
  checks: t.progress?.checks_needed ? [t.progress.checks ?? 0, t.progress.checks_needed] : undefined, ...extra,
})

/** An outside step from /plan/week (founder, quant, software skills beyond the syllabus): its area names its skill card. */
export type RawOutside = { area?: string; name?: string; skill?: string; done?: boolean; claimed?: boolean; checked?: boolean }
export type RawStep = { topic?: string; topic_name?: string; minutes?: number; why?: string } | null | undefined
const setByName = (name?: string) => (name ? SET.find((k) => k.name.toLowerCase() === name.toLowerCase()) : undefined)

/**
 * The student's own trail, one source with Tonight: behind you, up to two skill cards you already hold (proven first, then the
 * ones you said you know); here, /today's step (its skill card, or a task card when its topic feeds none); ahead, this week's
 * outside steps (their skill card by area: a founder's trail reads as founding work) woven with this week's plan blocks that
 * feed a card. A card is never drawn blank: a topic with no card is a task card with its kind's art, or left off.
 */
export function liveCardTrail(blocks: RawBlock[] | undefined, topics: RawTopic[] | undefined, days?: RawPlanDays, step?: RawStep, outside?: RawOutside[], max = 6): { cards: LiveCardData[]; here: number } {
  const by = new Map((topics ?? []).map((t) => [t.topic, t]))
  const seen = new Set<string>()
  /* here: the step Tonight shows */
  let here: LiveCardData | undefined
  if (step?.topic) {
    const m = by.get(step.topic)
    const cid = (blocks ?? []).find((b) => b.topic === step.topic)?.card_id
    const t = m && cid ? { ...m, card: cid } : m
    const name = step.topic_name ?? t?.name ?? step.topic
    here = t?.card ? asCard(t, { t: SET.find((k) => k.id === t.card)?.name ?? name, topic: name, minutes: step.minutes, when: dayOf(days, step.topic) })
      : { id: `step-${step.topic}`, t: name, topicId: step.topic, state: t?.state ?? 'not_started', task: 'step', minutes: step.minutes, checks: t?.progress?.checks_needed ? [t.progress.checks ?? 0, t.progress.checks_needed] : undefined, evidence: t ? evidenceWords(t) : undefined }
    if (here.card) seen.add(here.card)
  }
  /* ahead: outside steps by card, then this week's carded blocks, woven */
  const out: LiveCardData[] = []
  for (const o of outside ?? []) {
    if (o.done) continue
    const c = setByName(o.area)
    if (c) { if (seen.has(c.id)) continue; seen.add(c.id) }
    out.push(c ? { id: c.id, card: c.id, t: c.name, topic: o.name, state: o.checked ? 'proven' : o.claimed ? 'you_said_so' : 'not_started', when: 'Outside your courses' }
      : { id: `out-${o.skill ?? o.name}`, t: o.name ?? o.area ?? 'An outside step', topic: o.area, state: 'not_started', task: 'quest', when: 'Outside your courses' })
  }
  const week: LiveCardData[] = []
  for (const b of blocks ?? []) {
    const m = b.topic ? by.get(b.topic) : undefined
    const t = m && b.card_id ? { ...m, card: b.card_id } : m
    if (!t?.card || seen.has(t.card) || b.topic === step?.topic) continue
    seen.add(t.card)
    week.push(asCard(t, { minutes: b.minutes, done: !!b.done, topic: b.topic_name ?? t.name ?? t.topic, when: dayOf(days, t.topic) }))
  }
  const ahead: LiveCardData[] = []
  for (let i = 0; i < Math.max(out.length, week.length); i++) { if (out[i]) ahead.push(out[i]!); if (week[i]) ahead.push(week[i]!) }
  /* behind: the best topic per card the student already holds (proven, then said); a held card leaves the cards ahead,
     so a proven card the week still works on shows once, as held, and never vanishes from the trail */
  const held = new Map<string, RawTopic>()
  for (const t of topics ?? []) {
    if (!t.card || t.card === here?.card || RANK[t.state] < 1) continue
    const cur = held.get(t.card)
    if (!cur || RANK[t.state] > RANK[cur.state]) held.set(t.card, t)
  }
  const behind = [...held.values()].sort((a, b) => RANK[b.state] - RANK[a.state]).slice(0, 2).map((t) => asCard(t, { done: true }))
  const shown = new Set(behind.map((c) => c.card))
  const front = here ? [here, ...ahead.filter((c) => !c.card || !shown.has(c.card))] : ahead.filter((c) => !c.card || !shown.has(c.card))
  const cards = [...behind, ...front].slice(0, max)
  return { cards, here: Math.min(behind.length, Math.max(0, cards.length - 1)) }
}
