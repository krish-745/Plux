/**
 * Plan riff v3: the adapters from the backend's answers to the shapes the screens draw (Day, Version, Term, Goal).
 * Pure: no fetch, no store. A live answer that is empty stays empty; the sample only shows while the backend is away.
 */
import type { By, Day, ProofState, SessKind, Term, Version } from './data'

export type RawSession = { id: string; t: string; course: string; m: number; kind: SessKind; at?: string; card?: string }
export type RawDay = { on: string; d: string; date: string; label: { word: string; kind: 'event' | 'exam' | 'holiday' } | null; busy: string | null; sessions: RawSession[] }
export type RawPlanDays = { version?: number; today?: string; budget_minutes?: number; minutes?: number; exam_week?: boolean; schedule_status?: string; days?: RawDay[]; unscheduled?: { topic: string; name: string }[] }
export type RawTerm = { n: string; term: number; state: 'done' | 'now' | 'ahead'; spi: number | null; credits: number; courses: { code: string; t: string; kind: 'Compulsory' | 'Elective' | 'Slot' }[] }
export type RawDegree = { cpi?: number | null; target?: { cpi: number | null; cpi_source?: string | null; credits?: number }; credits_done?: number; credits_planned_ahead?: number; current_semester?: number; terms?: RawTerm[] }
export type RawGoal = { id: string; name: string; lead: boolean; own: boolean; ready: number; proven: number; of: number; mapped: boolean; plan_mode: string }
export type RawGoals = { goal_id?: string; goals?: RawGoal[] }
export type RawLogEntry = {
  version: number; day?: number | null; who?: string; origin?: string; kind?: string; what?: string; why?: string; effects?: string[]
  status?: string; can_put_back?: boolean; why_not?: string | null; objection?: string | null
  change?: { named?: { added?: { name: string }[]; removed?: { name: string }[]; inserted?: { name: string }[]; pruned?: { name: string }[] } }
}

const WEEKDAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

/** The planner's week runs Monday to Sunday. The screen rolls it from today: today first, then the days after it, then
 *  the days already gone, moved on a week (same weekday, date + 7) so the next six days always show. A moved day has
 *  no sessions yet (the planner hasn't planned past this Sunday) and keeps only its timetable, not last week's events. */
export const liveDays = (raw: RawPlanDays | undefined): Day[] => {
  const ds = (raw?.days ?? []).map((d) => ({ on: d.on, d: d.d, date: d.date, label: d.label ?? undefined, busy: d.busy ?? undefined, sessions: d.sessions }))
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
/** "Day 12" on the student's own clock: the log keeps days, not dates. */
const WHEN = (day?: number | null) => (day == null ? 'Earlier' : `Day ${Math.floor(day)}`)

export type LiveVersion = Version & { canPutBack: boolean; whyNot: string | null; putBack: boolean; objection: string | null }

/** A plan-log entry as a version card: what it did, why, who, and what moved (named, from the change's own diff). */
export function liveVersion(e: RawLogEntry): LiveVersion {
  const n = e.change?.named
  const moved: Version['moved'] = [
    ...(n?.added ?? []).map((x) => ({ t: x.name, kind: 'added' as const })),
    ...(n?.removed ?? []).map((x) => ({ t: x.name, kind: 'removed' as const })),
    ...(n?.inserted ?? []).map((x) => ({ t: x.name, kind: 'added' as const, to: 'This week' })),
    ...(n?.pruned ?? []).map((x) => ({ t: x.name, kind: 'removed' as const })),
  ]
  return {
    v: e.version, when: WHEN(e.day), why: e.what || e.why || `Version ${e.version}`, by: BY[e.origin ?? ''] ?? 'You', source: e.who ?? '', moved, slipped: e.effects ?? [], tier: 'applied',
    canPutBack: e.can_put_back === true, whyNot: e.why_not ?? null, putBack: e.status === 'put_back', objection: e.objection ?? null,
  }
}
/** Oldest first, like the sample. */
export const liveVersions = (entries: RawLogEntry[] | undefined): LiveVersion[] => [...(entries ?? [])].sort((a, b) => a.version - b.version).map(liveVersion)

export const liveTerms = (raw: RawDegree | undefined): Term[] =>
  (raw?.terms ?? []).map((t) => ({ n: t.n, state: t.state, spi: t.spi ?? undefined, credits: t.credits, courses: t.courses, cards: [] }))

export type RawBlock = { topic?: string; topic_name?: string; minutes?: number; done?: boolean }
export type RawTopic = { topic: string; name?: string; state: ProofState; for_goal?: boolean }
/** One card of the student's own: a topic, its name and where its proof stands. */
export type LiveCardData = { id: string; t: string; state: ProofState; minutes?: number; done?: boolean; forGoal?: boolean }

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
export const liveDeck = (topics: RawTopic[] | undefined): LiveCardData[] =>
  (topics ?? []).map((t) => ({ id: t.topic, t: t.name ?? t.topic, state: t.state, forGoal: !!t.for_goal }))
