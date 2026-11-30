/**
 * The plan's change log: every change Funda makes or proposes, with its reason and source (CHG, HOME-02, PLAN-06).
 * Home shows the open ones as change cards, Plan lists all of them as history, the Fork and the admin's time
 * machine add to it. Also the things a student records against Funda: flags, objections and corrections.
 * Sample data only. Nothing here calls a model.
 */
import { proxy } from 'valtio/vanilla'
import { journey, persona, setProof, type PersonaId } from '@/base/journey'
import { prefs } from './prefs'
import { resetEvidence } from './evidence'

export type Tier = 1 | 2 | 3
/** applied: Funda did it and it can be undone. proposed: waits for Approve or Not this. */
export type ChangeState = 'applied' | 'approved' | 'proposed' | 'undone' | 'declined'
export interface Change {
  id: string
  persona: PersonaId
  tier: Tier
  title: string
  why: string
  source: string
  day: number
  state: ChangeState
  /** Off Home once the student has dealt with it; it stays in history. */
  seen?: boolean
  /** The best valid alternative, offered after "Not this" (CHG-06). */
  alt?: { title: string; why: string }
  reason?: string
  href?: string
  /** The last day this still makes sense; after it, it leaves Home (a sprint for an exam that's over). */
  until?: number
  /** R-014: what it was and what it is now, in plain words */
  before?: string
  after?: string
  /** R-254: the plan-value factor that moved */
  factor?: Factor
}
/** The plan value's factors (`04e` §10), each in plain words for a change card. */
export type Factor = 'need' | 'gap' | 'opens' | 'urgency' | 'due'
export const FACTOR_WORD: Record<Factor, string> = { need: 'What your goal needs', gap: 'How far you are from it', opens: 'What it opens', urgency: 'How soon it’s needed', due: 'A review falling due' }
export interface Note { id: string; persona: PersonaId; day: number; what: string; detail: string }

export const TIER_WORD: Record<Tier, string> = { 1: 'Small change', 2: 'Plan change', 3: 'Big change' }
export const STATE_WORD: Record<ChangeState, string> = { applied: 'Done by Plux', approved: 'You approved', proposed: 'Waiting for you', undone: 'You undid it', declined: 'You said not this' }
export const NOT_THIS = ['Not enough time', 'Not my goal right now', 'I’d rather choose', 'Something else']

/** Day 0 is Thursday 12 November 2026. Negative days are history from before today. */
const START = Date.UTC(2026, 10, 12)
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
export function dayLabel(day: number) {
  const d = new Date(START + day * 86400000)
  return `${DAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`
}
export function ago(day: number, today: number) {
  const n = today - day
  return n === 0 ? 'Today' : n === 1 ? 'Yesterday' : n < 7 ? `${n} days ago` : dayLabel(day)
}

const seed = (): Change[] => [
  { id: 'db-move', persona: 'sde', tier: 2, title: 'I moved Databases up to Sem 5', why: 'You said backend at a product company, and backend rounds test SQL early.', source: 'Your goal, set on 3 Nov', day: 0, state: 'applied', href: '#map', before: 'Databases in Sem 6', after: 'Databases in Sem 5', factor: 'need' },
  { id: 'rec-review', persona: 'sde', tier: 1, title: 'Recursion review moved to tonight', why: '2 of 4 right since August. Without a review it fades before Friday.', source: 'From 4 checks', day: 0, state: 'applied', before: 'Review on Saturday', after: 'Review tonight', factor: 'due' },
  { id: 'os-sprint', persona: 'sde', tier: 3, title: 'Start an OS sprint on Monday', why: 'The mid-sem is in 19 days and Scheduling is at 3 of 5. Twenty minutes a day covers it.', source: 'Institute calendar', day: 0, state: 'proposed', until: 18, before: 'Scheduling at your normal pace', after: '20 minutes a day from Monday', factor: 'urgency', alt: { title: 'A lighter OS sprint from Wednesday', why: 'Ten minutes a day. Ready by the exam, with less margin: about 70% instead of 80%.' } },
  { id: 'add-int', persona: 'sde', tier: 3, title: 'Added the Interviews branch', why: 'Placements open in Sem 7, and timed sets need a term of practice.', source: 'You approved it', day: -9, state: 'approved', seen: true },
  { id: 'first-plan', persona: 'sde', tier: 3, title: 'Your first plan', why: 'Four branches for the Backend engineer journey, from your goal and two short checks.', source: 'Onboarding', day: -14, state: 'approved', seen: true },

  { id: 'proto-back', persona: 'pm', tier: 2, title: 'I moved Prototyping back', why: 'You haven’t talked to enough people yet to know what to build.', source: 'From 2 interview logs', day: 0, state: 'applied', href: '#map', before: 'Prototyping this month', after: 'Prototyping after 5 interviews', factor: 'gap' },
  { id: 'met-review', persona: 'pm', tier: 1, title: 'Metrics review moved to tonight', why: '1 of 3 right since September. You keep reaching for signups.', source: 'From 3 checks', day: 0, state: 'applied', before: 'Review next week', after: 'Review tonight', factor: 'due' },
  { id: 'int-sprint', persona: 'pm', tier: 3, title: 'Five interviews by Friday', why: 'You’ve done two. Three more gives you enough to pick a segment.', source: 'Your deadline', day: 0, state: 'proposed', before: 'Two interviews done', after: 'Five by Friday', factor: 'urgency', alt: { title: 'Three interviews by next Wednesday', why: 'Slower, but still enough to compare two segments.' } },
  { id: 'first-plan-pm', persona: 'pm', tier: 3, title: 'Your first plan', why: 'Four branches for the Product founder journey, from your goal and two short checks.', source: 'Onboarding', day: -14, state: 'approved', seen: true }
]

export const log = proxy({
  today: 0,
  changes: seed(),
  flags: [] as Note[],
  objections: [] as Note[],
  corrections: [] as Note[],
  memories: [] as Note[]
})

let n = 0
const uid = (p: string) => `${p}-${++n}`
const mine = (c: Change) => c.persona === journey.personaId
export const find = (id: string) => log.changes.find((c) => c.id === id)

/** HOME-02: up to three, newest first, that still want the student's attention. */
export const openChanges = () =>
  newest(log.changes.filter((c) => mine(c) && !c.seen && (c.until === undefined || log.today <= c.until) && (c.state === 'applied' || c.state === 'proposed')))
    .slice(0, 3)
/** PLAN-06: everything, newest first. */
export const history = () => newest(log.changes.filter(mine))
/** Latest day first; on the same day, the one added last comes first. */
function newest(list: Change[]) {
  return list.reverse().sort((a, b) => b.day - a.day)
}

export function add(c: Omit<Change, 'id' | 'persona' | 'day'> & { id?: string }) {
  const made: Change = { ...c, id: c.id ?? uid('c'), persona: journey.personaId, day: log.today }
  log.changes.push(made)
  return made
}
export function undo(id: string) {
  const c = find(id)
  if (c) Object.assign(c, { state: 'undone', seen: true })
}
/** Undo is always one tap away, and so is putting it back. */
export function redo(id: string) {
  const c = find(id)
  if (c) Object.assign(c, { state: 'applied', seen: true, source: 'You put it back' })
}
export function keep(id: string) {
  const c = find(id)
  if (c) c.seen = true
}
export function approve(id: string) {
  const c = find(id)
  if (c) Object.assign(c, { state: 'approved', seen: true })
}
/** CHG-06: the reason is recorded with its source, then the best valid alternative is offered in its place. */
export function decline(id: string, reason: string) {
  const c = find(id)
  if (!c) return null
  Object.assign(c, { state: 'declined', seen: true, reason })
  log.corrections.push({ id: uid('p'), persona: c.persona, day: log.today, what: `Preference: ${reason.toLowerCase()}`, detail: `You said this about “${c.title}”` })
  if (!c.alt) return null
  return add({ tier: c.tier, title: c.alt.title, why: c.alt.why, source: `After you said “${reason}”`, state: 'proposed', until: c.until })
}
export const isOn = (id: string) => {
  const c = find(id)
  return !!c && (c.state === 'applied' || c.state === 'approved')
}

export function record(kind: 'flags' | 'objections' | 'corrections' | 'memories', what: string, detail = '') {
  log[kind].push({ id: uid(kind[0]!), persona: journey.personaId, day: log.today, what, detail })
}

/* ── test-out and checks (CARD-12, OUT-04) ───────────────── */
export function provenBy(skillId: string, title: string, how: string, source = 'Test-out') {
  setProof(skillId, 'proven', how)
  add({ tier: 1, title: `${title} is proven, so I took its lessons out`, why: `${how}. No point teaching what you’ve shown you know.`, source, state: 'applied' })
}

/** ADM-05: back to the seed, every store. */
const JOURNEY_SEED = JSON.stringify({ personas: journey.personas, streak: journey.streak, points: journey.points })
export function resetAll() {
  const s = JSON.parse(JOURNEY_SEED)
  for (const k of Object.keys(s.personas) as PersonaId[]) journey.personas[k] = s.personas[k]
  journey.streak = s.streak
  journey.points = s.points
  for (const k of Object.keys(journey.shelves)) delete journey.shelves[k]
  for (const k of Object.keys(journey.added)) delete journey.added[k]
  log.today = 0
  log.changes = seed()
  log.flags = []
  log.objections = []
  log.corrections = []
  log.memories = []
  prefs.voice = 'Warm'
  prefs.also = ['pm']
  prefs.notSure = false
  prefs.seenLesson = false
  resetEvidence()
}

/** The readiness forecast for the goal date (PLAN-05), as a range because it's an estimate. */
export function forecast(ready: number) {
  const mid = Math.min(96, ready + 34)
  return { lo: Math.max(ready, mid - 7), hi: Math.min(100, mid + 6), by: persona().by }
}
