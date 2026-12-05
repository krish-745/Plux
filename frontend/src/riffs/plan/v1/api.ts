import { ApiError, get, post, sid, liveOr } from '@/api/client'
import { COURSE_TINT, DAYS, type By, type Course, type Day, type ProofState, type Sess, type Version } from './data'

/* ── what the backend sends (prototype/api/main.py, views.py, planlog.py, livesim.py) ── */
export type Block = { topic?: string; topic_name?: string; reason?: string; minutes?: number; items?: Array<{ id: string; done?: boolean }> }
export type CalendarDay = {
  on: string; phase?: string; vacation?: boolean; holiday?: { name?: string } | string | null; non_teaching_reason?: string | null
  events?: Array<{ name?: string; title?: string }>; assessments?: Array<{ id: string; kind?: string; start?: string; end?: string }>
}
export type WeekResponse = {
  version?: number; budget_minutes?: number; minutes?: number; exam_week?: boolean; blocks?: Block[]
  deferred?: string[]; no_material_count?: number; outside?: unknown[]
  calendar?: {
    today?: string; days?: CalendarDay[]; day_targets?: Array<{ on: string; minutes: number }>
    schedule?: { status?: string; sessions?: Array<{ topic: string; on: string; start_minute: number; end_minute: number }> }
  }
}
export type SemesterCourse = { code: string; name?: string; credits?: number | null; type?: string | null; slot?: string | null; feeds?: string[]; compulsory?: boolean }
export type SemesterResponse = { version?: number; goal_id?: string; goal?: string; semesters?: Array<{ semester: number; current?: boolean; credits?: number; courses?: SemesterCourse[] }> }
/** livesim.past_weeks: each block carries `status` (done | partial | failed | missed) and `name` */
export type PastWeek = { week: number; start_day?: number; version_from?: number; version_to?: number; blocks?: Array<{ topic?: string; name?: string; status?: string } & Record<string, unknown>>; summary?: unknown }
export type PastResponse = { weeks?: PastWeek[] }
export type PlanLogEntry = {
  version: number; day?: number | null; who?: string; origin?: string; kind?: string; what?: string; why?: string; reason?: string
  effects?: string[]; control?: string; status?: 'applied' | 'put_back' | 'changed_again' | string; can_put_back?: boolean
  why_not?: string | null; reverts?: number | null; reverted_by?: number | null; objection?: string | null; evidence?: boolean
}
/** C30: the route returns {entries, more} (planlog.view), not next_before */
export type PlanLogResponse = { entries?: PlanLogEntry[]; more?: boolean }
/** C31: `bar` dropped, nothing reads it */
export type ModelResponse = { topics?: Array<{ topic: string; name?: string; state: ProofState }> }
/** GET /api/students/{sid}/record (academic_record.py): one row per course taken, and credits done by term */
export type RecordRow = { term: number; course_code: string; credits?: number | null; grade_scale?: number | null; grade?: number | null; result?: string | null; backlog?: boolean }
export type RecordResponse = { records?: RecordRow[]; credits_done_by_term?: Record<string, number> }
export type TodayResponse = { step?: { topic?: string; topic_name?: string } | null; student?: { cgpa?: number | null } }

/** Live numbers only when /plan/week answered; otherwise undefined, so the screen keeps its sample values (never "0 min"). */
export function adaptWeek(raw: WeekResponse, live: boolean, sample: Day[] = DAYS) {
  const num = (n: unknown) => (live && typeof n === 'number' ? n : undefined)
  return { live, days: live ? adaptDays(raw) : sample, minutes: num(raw.minutes), budget_minutes: num(raw.budget_minutes), blocks: raw.blocks ?? [], left: live ? leftOut(raw) : null }
}

/** what the live week leaves out, in the screen's three rows; only rows the route has a count for */
export function leftOut(raw: WeekResponse): Array<{ icon: string; t: string; body: string }> {
  const out: Array<{ icon: string; t: string; body: string }> = []
  const def = raw.deferred?.length ?? 0
  const nm = raw.no_material_count ?? 0
  const os = raw.outside?.length ?? 0
  if (def) out.push({ icon: 'clock', t: 'Left for later', body: `${def} topic${def === 1 ? '' : 's'} wait for a later week${raw.exam_week ? ', after the exams' : ''}.` })
  if (nm) out.push({ icon: 'book', t: 'No material yet', body: `${nm} topic${nm === 1 ? ' has' : 's have'} no notes or questions yet, so ${nm === 1 ? 'it gets' : 'they get'} no sessions.` })
  if (os) out.push({ icon: 'rocket', t: 'Outside your courses', body: `${os} outside step${os === 1 ? '' : 's'} this week. A person checks ${os === 1 ? 'it' : 'them'}, not a quiz.` })
  return out
}

/**
 * C31: where the student is = today's step (/today step.topic_name), else the week's first block. Never model.topics[0]:
 * the model sorts by proof state. Null when neither has one (exam window, no plan), so the screen says so plainly.
 */
export function currentTopic(today: TodayResponse | null, week: WeekResponse | null): string | null {
  const s = today?.step
  if (s) return s.topic_name ?? s.topic ?? null
  const b = week?.blocks?.[0]
  return b ? (b.topic_name ?? b.topic ?? null) : null
}

/* ── week: the backend's seven calendar days, with its blocks on them ── */
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const hhmm = (m: number) => { const h = Math.floor(m / 60); const mm = m % 60; return `${((h + 11) % 12) + 1}${mm ? `:${String(mm).padStart(2, '0')}` : ''} ${h < 12 ? 'am' : 'pm'}` }
const inRange = (on: string, a?: { start?: string; end?: string }) => !!a?.start && !!a.end && a.start <= on && on <= a.end

function label(d: CalendarDay): Day['label'] {
  if (d.assessments?.some((a) => inRange(d.on, a))) return { word: 'Exams', kind: 'exam' }
  const hol = d.holiday
  if (hol) return { word: typeof hol === 'string' ? hol : hol.name ?? 'Holiday', kind: 'holiday' }
  const ev = d.events?.[0]
  if (ev) return { word: ev.name ?? ev.title ?? 'Event', kind: 'event' }
  if (d.vacation) return { word: 'Vacation', kind: 'holiday' }
  return undefined
}
/** a block's kind from the planner's reason code (reasons.py BLOCK_WHY), in the screen's four words. In an exam week
 * every block is revision. Unknown codes read as practice. */
export function kindOf(reason?: string, examWeek = false): Sess['kind'] {
  if (examWeek) return 'revision'
  const r = reason ?? ''
  if (r === 'REVIEW' || r === 'BRIDGE_VERIFY') return 'review'
  if (r === 'COURSE_PATH' || r === 'GOAL_PATH' || r === 'GOAL_GAP' || r === 'OPTION_A') return 'new'
  return 'practice' // REMEDIATION, REMEDIATE_*, unknown
}

/**
 * Days from calendar.days (Mon..Sun, today marked). Sessions sit where calendar.schedule placed them (with a time); when
 * the schedule isn't 'scheduled' (no availability given yet), blocks fill days in plan order by the day_targets minutes,
 * from today on, with no clock time. No sample session, clash or proposal is ever added to a live day.
 */
export function adaptDays(raw: WeekResponse, courseOf: (topicName: string) => string = () => 'Goal'): Day[] {
  const cal = raw.calendar
  const cdays = cal?.days ?? []
  if (!cdays.length) return []
  const blocks = raw.blocks ?? []
  const byTopic = new Map(blocks.map((b) => [b.topic ?? '', b]))
  const sess = (b: Block, on: string, at?: string): Sess => {
    const t = b.topic_name ?? b.topic ?? 'A step'
    return { id: `${b.topic ?? t}@${on}`, t, course: courseOf(t), m: b.minutes ?? 0, kind: kindOf(b.reason, raw.exam_week === true), ...(at ? { at } : {}) }
  }
  const placed = new Map<string, Sess[]>(cdays.map((d) => [d.on, []]))
  const sch = cal?.schedule
  if (sch?.status === 'scheduled' && sch.sessions?.length) {
    for (const s of sch.sessions) { const b = byTopic.get(s.topic); if (b) placed.get(s.on)?.push(sess(b, s.on, hhmm(s.start_minute))) }
  } else if (blocks.length) {
    const left = new Map((cal?.day_targets ?? []).map((t) => [t.on, t.minutes]))
    const from = cdays.filter((d) => !cal?.today || d.on >= cal.today).map((d) => d.on)
    let i = 0
    for (const b of blocks) {
      if (!from.length) break
      let j = i
      while (j < from.length && (left.get(from[j]!) ?? 0) < (b.minutes ?? 0)) j++
      // a block bigger than every day left goes on the last day; it never drops, and never drops the blocks after it
      if (j >= from.length) j = from.length - 1
      i = j
      const on = from[i]!
      left.set(on, (left.get(on) ?? 0) - (b.minutes ?? 0))
      placed.get(on)!.push(sess(b, on))
    }
  }
  return cdays.map((d) => {
    const dt = new Date(`${d.on}T00:00:00`)
    const today = d.on === cal?.today
    return { d: today ? 'Today' : WD[dt.getDay()]!, date: today ? `${WD[dt.getDay()]} ${dt.getDate()}` : String(dt.getDate()), label: label(d), sessions: placed.get(d.on) ?? [] }
  })
}

/* ── semester: this term's courses ── */
const TINTS: Course['tint'][] = ['pis', 'lav', 'blue', 'paper']
/** The current semester's courses (or the first, when none is flagged current). Topics are the route's `feeds` (at most
 * 6 names), each with its proof state from /model by name; no week placement exists (GAP in Semester.tsx). */
export type SemTerm = { n: number; current: boolean; credits: number; courses: { code: string; t: string; kind: Course['kind'] }[] }
export function adaptSemester(raw: SemesterResponse, model: ModelResponse): { n: number; credits: number; courses: Course[]; terms: SemTerm[] } | null {
  const sems = raw.semesters ?? []
  const cur = sems.find((s) => s.current) ?? sems[0]
  if (!cur) return null
  const state = new Map((model.topics ?? []).map((t) => [t.name ?? t.topic, t.state]))
  const courses = (cur.courses ?? []).map((c, i): Course => ({
    code: c.code, t: c.name ?? c.code, cr: c.credits ?? 0,
    kind: c.compulsory ? 'Compulsory' : c.slot ? 'Slot' : 'Elective',
    syllabus: (c.feeds?.length ?? 0) > 0, tint: TINTS[i % TINTS.length]!,
    topics: (c.feeds ?? []).map((f) => ({ t: f, state: state.get(f) ?? 'not_started', micro: [] })),
  }))
  const terms = sems.map((t): SemTerm => ({ n: t.semester, current: t === cur, credits: t.credits ?? 0,
    courses: (t.courses ?? []).map((c) => ({ code: c.code, t: c.name ?? c.code, kind: c.compulsory ? 'Compulsory' : c.slot ? 'Slot' : 'Elective' })) }))
  return { n: cur.semester, credits: cur.credits ?? courses.reduce((a, c) => a + c.cr, 0), courses, terms }
}
const TINT_VAR: Record<Course['tint'], string> = { pis: 'var(--c-pis)', lav: 'var(--c-lav)', blue: 'var(--c-blue)', paper: 'var(--note)' }
export const tintVar = (c: Pick<Course, 'code' | 'tint'>) => COURSE_TINT[c.code] ?? TINT_VAR[c.tint]

/* ── record → done terms ── */
export type DoneTerm = { n: string; spi: number | null; credits: number; courses: { code: string; t: string; kind: 'Compulsory' }[] }
/** Each finished term from the record, oldest first. SPI is the credit-weighted grade on a 10 scale over rows with a
 * grade (null when none has one); credits are the route's credits_done_by_term. No term in the record: []. */
export function adaptRecord(raw: RecordResponse): { terms: DoneTerm[]; done: number } {
  const rows = raw.records ?? []
  const byTerm = new Map<number, RecordRow[]>()
  for (const r of rows) byTerm.set(r.term, [...(byTerm.get(r.term) ?? []), r])
  const terms = [...byTerm.keys()].sort((a, b) => a - b).map((t): DoneTerm => {
    const rs = byTerm.get(t)!
    const g = rs.filter((r) => typeof r.grade === 'number' && (r.credits ?? 0) > 0)
    const w = g.reduce((a, r) => a + r.credits!, 0)
    const spi = w ? Math.round((g.reduce((a, r) => a + (r.grade! / (r.grade_scale || 10)) * 10 * r.credits!, 0) / w) * 100) / 100 : null
    return { n: `Sem ${t}`, spi, credits: raw.credits_done_by_term?.[String(t)] ?? rs.reduce((a, r) => a + (r.credits ?? 0), 0), courses: rs.map((r) => ({ code: r.course_code, t: r.course_code, kind: 'Compulsory' as const })) }
  })
  return { terms, done: Object.values(raw.credits_done_by_term ?? {}).reduce((a, n) => a + n, 0) }
}

/* ── plan-log → Version cards ── */
const BY: Record<string, By> = { student_ui: 'You', student_chat: 'You', professor: 'Plux', evidence: 'Plux', system: 'Plux', admin: 'Institute' }
export type LiveVersion = Version & { live: true; canPutBack: boolean; whyNot: string | null; status: string; objection: string | null; note: string; evidence: boolean }
/** Newest-first entries → Version cards, oldest first (as versions() returns them). Unknown origins read as Plux. */
export function adaptLog(entries: PlanLogEntry[]): LiveVersion[] {
  return [...entries].sort((a, b) => a.version - b.version).map((e) => ({
    v: e.version,
    when: e.day != null ? `Day ${Math.floor(e.day)}` : '',
    why: e.what || e.why || `Version ${e.version}`,
    by: BY[e.origin ?? ''] ?? 'Plux',
    source: e.who ?? 'Your plan',
    moved: [], slipped: e.effects ?? [], tier: 'applied',
    live: true, canPutBack: e.can_put_back === true, whyNot: e.why_not ?? null, status: e.status ?? 'applied',
    objection: e.objection ?? null, note: e.why ?? '', evidence: e.evidence === true,
  }))
}
export const isLive = (v: Version): v is LiveVersion => (v as Partial<LiveVersion>).live === true

/* ── past weeks → history ── */
export type PastLine = { week: number; versions: string; blocks: number; done: number }
export function adaptPast(raw: PastResponse): PastLine[] {
  return (raw.weeks ?? []).map((w) => {
    const bs = Array.isArray(w.blocks) ? w.blocks : []
    return { week: w.week, versions: w.version_from != null && w.version_to != null && w.version_to !== w.version_from ? `v${w.version_from} → v${w.version_to}` : '',
      blocks: bs.length, done: bs.filter((b) => b.status === 'done').length }
  })
}

export type LivePlan = Awaited<ReturnType<typeof loadPlan>>

export async function loadPlan() {
  const student = sid()
  const [week, semester, past, log, model, today, record] = await Promise.all([
    liveOr(() => get<WeekResponse>(`/api/students/${student}/plan/week`), {}, 'plan/week'),
    liveOr(() => get<SemesterResponse>(`/api/students/${student}/plan/semester`), {}, 'plan/semester'),
    liveOr(() => get<PastResponse>(`/api/students/${student}/plan/past`), { weeks: [] }, 'plan/past'),
    liveOr(() => get<PlanLogResponse>(`/api/students/${student}/plan-log`), { entries: [] }, 'plan-log'),
    liveOr(() => get<ModelResponse>(`/api/students/${student}/model`), { topics: [] }, 'model'),
    liveOr(() => get<TodayResponse>(`/api/students/${student}/today?minutes=30`), { step: null }, 'today'),
    liveOr(() => get<RecordResponse>(`/api/students/${student}/record`), {}, 'record'),
  ])
  const sem = semester.live ? adaptSemester(semester.data, model.data) : null
  const names = new Map((sem?.courses ?? []).flatMap((c) => c.topics.map((t) => [t.t, c.code] as const)))
  const wk = adaptWeek(week.data, week.live)
  if (week.live) wk.days = adaptDays(week.data, (t) => names.get(t) ?? 'Goal')
  return {
    week: wk,
    semester: sem, past: past.live ? adaptPast(past.data) : null,
    log: { entries: log.data.entries ?? [], more: log.data.more ?? false, live: log.live, versions: log.live ? adaptLog(log.data.entries ?? []) : null },
    /** "You're at": null when no live call answered (the sample shows); '' when live but there is no step today */
    /** done terms from GET /record; null offline (the sample terms show) */
    record: record.live ? adaptRecord(record.data) : null,
    /** CGPA from the student card: undefined offline (sample), null when the student hasn't given it */
    cgpa: today.live ? (typeof today.data.student?.cgpa === 'number' ? today.data.student.cgpa : null) : undefined,
    here: today.live || week.live ? (currentTopic(today.live ? today.data : null, week.live ? week.data : null) ?? '') : null,
    live: week.live || semester.live || past.live || log.live || model.live || today.live || record.live,
  }
}

/* ── writes: only for a version from the LIVE plan-log, and only what that entry allows ── */
export type LogRef = { live?: boolean; entries?: PlanLogEntry[] } | null | undefined
/** The live plan-log entry for a version, or undefined when the log call failed or has no such version (sample versions). */
export function liveEntry(log: LogRef, version: number): PlanLogEntry | undefined {
  return log?.live ? log.entries?.find((e) => e.version === version) : undefined
}
export const canObject = (e: PlanLogEntry | undefined) => !!e && !e.objection && (e.can_put_back === true || e.evidence === true)

/** A write's outcome, said in words: ok only on a 2xx that did what was asked. */
export type WriteResult = { ok: true; status: string; body: unknown } | { ok: false; status: string; error: string; proposal?: number }
const errText = (e: unknown) => {
  if (e instanceof ApiError) { try { const d = JSON.parse(e.body).detail; return typeof d === 'string' ? d : e.body } catch { return e.body || e.message } }
  return e instanceof Error ? e.message : String(e)
}

/** POSTs only for a live version the backend says can be put back; otherwise null and nothing is sent. */
export async function putBack(log: LogRef, version: number): Promise<WriteResult | null> {
  if (liveEntry(log, version)?.can_put_back !== true) return null
  try {
    const out = await post<{ status?: string; blocked_by?: string; id?: number }>(`/api/students/${sid()}/plan-log/${version}/put-back`)
    const st = out?.status ?? 'unknown'
    // 200 also carries 'proposed' (waits for approval) and 'stale': only 'applied' is put back
    if (st === 'applied') return { ok: true, status: st, body: out }
    // a put-back that moves something surprising comes back as a proposal of its own (proposals.put_back): the student
    // approves or declines it right here (answerProposal), with the id from this answer
    if (st === 'proposed' && typeof out.id === 'number') return { ok: false, status: st, error: 'Waiting for your yes: putting this back changes more than this one step.', proposal: out.id }
    return { ok: false, status: st, error: out?.blocked_by ?? `Not put back (${st}).` }
  } catch (e) { return { ok: false, status: 'error', error: errText(e) } }
}
/** POSTs only for a live version that is put-back-able or evidence, not already objected to; otherwise null. */
export async function objectTo(log: LogRef, version: number, note?: string): Promise<WriteResult | null> {
  if (!canObject(liveEntry(log, version))) return null
  try {
    const out = await post<{ ok?: boolean }>(`/api/students/${sid()}/plan-log/${version}/object`, { note })
    return out?.ok ? { ok: true, status: 'ok', body: out } : { ok: false, status: 'unknown', error: 'The objection was not saved.' }
  } catch (e) { return { ok: false, status: 'error', error: errText(e) } }
}

/** Approve or decline the put-back proposal that putBack just returned (only ever called with that id). */
export async function answerProposal(pid: number, yes: boolean): Promise<WriteResult> {
  try {
    const out = yes
      ? await post<{ status?: string; blocked_by?: string }>(`/api/students/${sid()}/proposals/${pid}/approve`)
      : await post<{ status?: string }>(`/api/students/${sid()}/proposals/${pid}/decline`, { reason: 'something_else' })
    const want = yes ? 'applied' : 'declined'
    return out?.status === want ? { ok: true, status: want, body: out } : { ok: false, status: out?.status ?? 'unknown', error: (out as { blocked_by?: string })?.blocked_by ?? `Not ${want} (${out?.status ?? 'no answer'}).` }
  } catch (e) { return { ok: false, status: 'error', error: errText(e) } }
}

/** POST /profile {cgpa}: ok only on a 2xx that isn't the blocked answer ({error: 'blocked'}, sent with 200). */
export async function saveCgpa(cgpa: number): Promise<WriteResult> {
  try {
    const out = await post<{ error?: string; detail?: { rule_text?: string } }>(`/api/students/${sid()}/profile`, { cgpa })
    return out?.error ? { ok: false, status: out.error, error: out.detail?.rule_text ?? 'The CGPA was not saved.' } : { ok: true, status: 'ok', body: out }
  } catch (e) { return { ok: false, status: 'error', error: errText(e) } }
}
