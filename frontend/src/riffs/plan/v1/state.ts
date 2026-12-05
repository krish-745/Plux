/**
 * Plan riff v1: one small valtio store. Every move the student makes can be taken back, and every rule is a pure
 * function of the store (state.test.ts).
 */
import { proxy } from 'valtio/vanilla'
import { runway, TERMS_LEFT } from '@/mvp/planRules'
import { answerProposal, loadPlan, objectTo, putBack, saveCgpa, tintVar, type LivePlan, type WriteResult } from './api'
import { COURSE_TINT, COURSES, DAYS, EXAM_DAYS, GOALS, RECORD, SKIPS, TERMS, VERSIONS, type Course, type Term, type Day, type Dist, type Scenario, type Version } from './data'

export type Sheet =
  | { k: 'card'; id: string } | { k: 'course'; code: string } | { k: 'day'; i: number } | { k: 'goals' } | { k: 'probe' }
  | { k: 'exams'; paper?: string } | { k: 'cards' } | { k: 'history'; v?: number } | { k: 'runway' } | { k: 'terms'; term?: string }
  | { k: 'electives' } | { k: 'registration' } | { k: 'deep'; id?: string } | { k: 'added' } | { k: 'row'; id: string }
  | null

export const plan = proxy({
  scenario: 'normal' as Scenario,
  dist: 'today' as Dist,
  /** which way the last step went, for the entrance */
  came: 'next' as 'next' | 'prev',
  /** only a pull back past the top lands at the end of the distance before; a click on the rail starts at the top */
  landEnd: false,
  mins: 10 as 5 | 10 | 30,
  sheet: null as Sheet,
  /** the student's own moves */
  added: [] as string[],
  letter: null as string | null,
  lead: 'sde',
  clashMoved: false,
  proposal: 'proposed' as 'proposed' | 'accepted' | 'declined',
  putBack: [] as number[],
  objected: {} as Record<number, string>,
  cgpa: RECORD.cpi as number | null,
  target: RECORD.target,
  electivePick: null as string | null,
  examDate: null as string | null,
  probe: {} as Record<string, { pred?: number; ans?: number }>,
  switching: null as string | null,
  live: null as LivePlan | null,
  /** live put-backs the backend turned into a proposal: version → proposal id, until the student answers it */
  pending: {} as Record<number, number>,
})

export const act = {
  scenario(s: Scenario) {
    plan.scenario = s
    plan.cgpa = s === 'nocgpa' ? null : RECORD.cpi
  },
  go(d: Dist, came: 'next' | 'prev' = 'next', edge = false) {
    plan.came = came
    plan.landEnd = edge && came === 'prev'
    plan.dist = d
    plan.sheet = null
  },
  open(s: Sheet) { plan.sheet = s },
  close() { plan.sheet = null },
  addBack(id: string) { if (!plan.added.includes(id)) plan.added.push(id) },
  undoAddBack(id: string) { plan.added = plan.added.filter((x) => x !== id) },
  lead(id: string) { plan.lead = id; plan.switching = null },
}

/** true when /plan/week answered: the week shows the backend's days only, never a sample session, clash or proposal */
export const liveWeek = (s = plan) => s.live?.week.live === true
export const days = (s = plan): Day[] => {
  if (s.live?.week.live) return s.live.week.days
  const base = s.scenario === 'exam' ? EXAM_DAYS : DAYS
  return base.map((d) => {
    let sessions = d.sessions
    if (d.clash && s.clashMoved) sessions = []
    if (d.d === 'Sun' && s.clashMoved) sessions = [...sessions, { ...DAYS[1]!.sessions[0]!, id: 's1-moved', at: '11 am' }]
    if (d.d === 'Thu') sessions = [...sessions, ...s.added.map((id) => { const x = SKIPS.find((k) => k.id === id)!; return { id: `add-${id}`, t: x.t, course: 'Goal', m: x.mins, kind: 'new' as const, at: '9 pm', added: true } })]
    if (d.d === 'Thu' && s.proposal === 'accepted') sessions = [...sessions, { id: 'timed', t: 'Timed sets', course: 'Goal', m: 20, kind: 'practice' as const, at: '7 pm' }]
    return { ...d, sessions, clash: s.clashMoved ? undefined : d.clash }
  })
}
export const weekMinutes = (s = plan) => days(s).reduce((a, d) => a + d.sessions.reduce((b, x) => b + x.m, 0), 0)
export const fmtMin = (m: number) => (m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60}` : ''}`)

/** this term's courses: live from /plan/semester when it answered, else the sample */
export const courses = (s = plan): Course[] => s.live?.semester?.courses ?? COURSES
export const courseBy = (code: string, s = plan) => courses(s).find((c) => c.code === code)
/** a course's pastel: the sample's fixed tints, else the live course's own */
export const tintOf = (code: string, s = plan) => { const c = courseBy(code, s); return COURSE_TINT[code] ?? (c ? tintVar(c) : undefined) }

/** Every term: done ones from GET /record, this one and those ahead from /plan/semester, when both answered; else the
 * sample. Live terms carry no trail cards (GAP: no card-to-term link on any route). */
export function terms(s = plan): Term[] {
  const rec = s.live?.record
  const sem = s.live?.semester
  if (!rec || !sem) return TERMS
  const cur = sem.n
  const done: Term[] = rec.terms.filter((t) => Number(t.n.slice(4)) < cur).map((t) => ({ n: t.n, state: 'done', ...(t.spi != null ? { spi: t.spi } : {}), credits: t.credits, courses: t.courses, cards: [] }))
  const ahead: Term[] = sem.terms.filter((t) => t.n >= cur).map((t) => ({ n: `Sem ${t.n}`, state: t.n === cur ? 'now' : 'ahead', credits: t.credits, courses: t.courses, cards: [] }))
  return [...done, ...ahead]
}

/** the student's own moves become plan versions after the fixture history. With a live plan-log, ONLY its entries
 * (no sample version, no local move), so a write can never hit a version the student didn't see. */
export function versions(s = plan): Version[] {
  if (s.live?.log.versions) return s.live.log.versions
  const out = VERSIONS.map((v) => (v.tier === 'proposed' ? { ...v, tier: s.proposal === 'accepted' ? ('applied' as const) : v.tier } : v)).filter((v) => !(v.tier === 'proposed' && s.proposal === 'declined'))
  let n = VERSIONS.length + 1
  for (const id of s.added) {
    const x = SKIPS.find((k) => k.id === id)!
    out.push({ v: n++, when: 'Just now', why: `You added ${x.t} back`, by: 'You', source: 'You, on the trail’s end', tier: 'applied', moved: [{ t: x.t, kind: 'added', to: `Thu, ${x.mins} min` }], slipped: [] })
  }
  if (s.clashMoved) out.push({ v: n++, when: 'Just now', why: 'Search trees moved off the mock round', by: 'You', source: 'Your calendar', tier: 'applied', moved: [{ t: 'Search trees', kind: 'moved', from: 'Sat 6 pm', to: 'Sun 11 am' }], slipped: [] })
  if (s.lead !== 'sde') out.push({ v: n++, when: 'Just now', why: `You made ${GOALS.find((g) => g.id === s.lead)!.t} your lead goal`, by: 'You', source: 'You, on Goals', tier: 'applied', moved: [], slipped: [] })
  return out
}

/** OUT-14: the SPI each remaining term needs; null CGPA means the plan asks for it (T132) */
export function runwayOf(s = plan) {
  if (s.cgpa == null) return null
  // credits done: the record's when it has any, else the sample's
  const done = s.live?.record?.done || RECORD.done
  return runway(s.cgpa, done, s.target, TERMS_LEFT)
}

/**
 * The two plan-log writes (C32, C33). Each POSTs only for a live entry that allows it (api.ts gates), awaits the answer,
 * and on success reloads the plan so the card shows the log's own new state. Nothing changes on the screen otherwise:
 * the caller shows the error. Sample versions never post.
 */
export async function writeLog(kind: 'putBack' | 'object', v: number, note?: string, s = plan): Promise<WriteResult> {
  const log = s.live?.log
  const r = kind === 'putBack' ? await putBack(log, v) : await objectTo(log, v, note)
  if (!r) return { ok: false, status: 'not_allowed', error: 'This version can’t be changed from here.' }
  // 'proposed' is a 200 that made a revert proposal: remember it (the button turns off), and reload so the screen is current
  if (!r.ok && r.status === 'proposed' && r.proposal != null) s.pending[v] = r.proposal
  if (r.ok || r.status === 'proposed') s.live = await loadPlan()
  return r
}

/** approve or decline the put-back proposal putBack returned; reloads the plan on a 2xx that did it */
export async function decidePutBack(v: number, yes: boolean, s = plan): Promise<WriteResult> {
  const pid = s.pending[v]
  if (pid == null) return { ok: false, status: 'not_pending', error: 'Nothing is waiting for this change.' }
  const r = await answerProposal(pid, yes)
  if (r.ok) { delete s.pending[v]; s.live = await loadPlan() }
  return r
}

/** CGPA: live from the student card once the plan loads; a save POSTs /profile and changes the screen only on success.
 * Offline (no live plan) it stays the sample's local value, never posted. */
export async function setCgpa(n: number, s = plan): Promise<WriteResult> {
  if (!s.live || s.live.cgpa === undefined) { s.cgpa = n; return { ok: true, status: 'local', body: null } }
  const r = await saveCgpa(n)
  if (r.ok) { s.live = await loadPlan(); s.cgpa = s.live.cgpa ?? n }
  return r
}
