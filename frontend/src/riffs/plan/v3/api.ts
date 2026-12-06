import { api, get, post, sid, liveOr, missed } from '@/api/client'
import { DAYS, type Day, type ProofState } from './data'
import type { RawDegree, RawGoals, RawLogEntry, RawPlanDays } from './live'
import { applyLive, plan } from './state'

/** An outside step (progress.outside_steps over the plan's self_study): the skill and its name for sure; the learning
 *  links (`resources`) come from the planner's recommended() and may be missing. */
export type OutsideStep = { skill: string; name?: string; area?: string; done?: boolean; claimed?: boolean; checked?: boolean; resources?: { title?: string; url?: string }[] }
/** A goal as GET /api/goals describes it (goal_graphs.plan_scope): guidance goals carry outside links to start from. */
export type GoalScope = { id: string; plan_mode?: string; resources?: { title: string; url: string }[] }
export type WeekResponse = { no_material_count?: number; deferred?: string[]; outside?: OutsideStep[]; exam_week?: boolean; version?: number; budget_minutes?: number; minutes?: number; blocks?: Array<{ topic?: string; topic_name?: string; minutes?: number; items?: Array<{ id: string; done?: boolean }> }> }
export type SemesterTimeline = { today?: string; term_start?: string | null; term_end?: string | null; week_now?: number; weeks?: number; spans?: { kind: string; label: string; start: string; end: string; start_week: number; end_week: number }[] }
export type SemesterResponse = { timeline?: SemesterTimeline; version?: number; goal_id?: string; goal?: string; semesters?: { semester: number; current?: boolean; credits?: number; courses?: { code: string; name: string; credits?: number | null; type?: string | null; feeds?: string[] }[] }[] }
export type PastResponse = { weeks?: unknown[] }
export type PlanLogEntry = { version?: number; can_put_back?: boolean } & Record<string, unknown>
export type PlanLogResponse = { entries?: PlanLogEntry[]; next_before?: number | null }
export type ModelResponse = { topics?: Array<{ topic: string; name?: string; state: ProofState; bar?: unknown }> }

/** Live numbers only when /plan/week answered; otherwise undefined, so the screen keeps its sample values (never "0 min"). */
export function adaptWeek(raw: WeekResponse, live: boolean, sample: Day[] = DAYS) {
  const num = (n: unknown) => (live && typeof n === 'number' ? n : undefined)
  return { live, days: sample, minutes: num(raw.minutes), budget_minutes: num(raw.budget_minutes), blocks: raw.blocks ?? [], noMaterial: raw.no_material_count ?? 0, deferred: raw.deferred ?? [], outside: (raw.outside ?? []).filter((x) => !!x?.skill) }
}

/** The topic the student is at: the model's first topic, by its readable name. Null when the call failed. */
export function adaptModelTopic(raw: ModelResponse, live: boolean): string | null {
  const t = live ? raw.topics?.[0] : undefined
  return t ? (t.name ?? t.topic) : null
}

export type LivePlan = Awaited<ReturnType<typeof loadPlan>>
export type RawProposal = { id: number; kind?: string; payload?: { version?: number }; reason?: string; surprise_words?: string; preview?: { added?: string[]; removed?: string[]; moved?: string[] } }
export type CalExam = { id: string; exam_date: string; course_id: string }

export async function loadPlan() {
  missed.clear() // a new page load starts with a clean slate (see api/OfflineNotice.tsx)
  const student = sid()
  const base = `/api/students/${student}`
  const [week, semester, past, log, model, days, degree, goals, today, proposals, calendar, catalog] = await Promise.all([
    liveOr(() => get<WeekResponse>(`${base}/plan/week`), {}, 'plan/week'),
    liveOr(() => get<SemesterResponse>(`${base}/plan/semester`), {}, 'plan/semester'),
    liveOr(() => get<PastResponse>(`${base}/plan/past`), { weeks: [] }, 'plan/past'),
    liveOr(() => get<PlanLogResponse & { entries?: RawLogEntry[] }>(`${base}/plan-log?limit=100`), { entries: [] }, 'plan-log'),
    liveOr(() => get<ModelResponse>(`${base}/model`), { topics: [] }, 'model'),
    liveOr(() => get<RawPlanDays>(`${base}/plan/days`), {}, 'plan/days'),
    liveOr(() => get<RawDegree>(`${base}/plan/degree`), {}, 'plan/degree'),
    liveOr(() => get<RawGoals>(`${base}/goals/overview`), {}, 'goals/overview'),
    liveOr(() => get<{ step?: { topic?: string; topic_name?: string; reason_words?: string; why?: string; minutes?: number } | null }>(`${base}/today`), {}, 'today'),
    liveOr(() => get<RawProposal[]>(`${base}/proposals`), [], 'proposals'),
    liveOr(() => get<{ today?: string; exams?: CalExam[] }>(`/api/calendar/student/${student}`), {}, 'calendar'),
    /* the goals' outside links (guidance goals): a plain read, so a miss in strict mode doesn't fail the whole page */
    get<GoalScope[]>('/api/goals').catch(() => [] as GoalScope[]),
  ])
  return {
    week: adaptWeek(week.data, week.live),
    semester: semester.data, past: past.data, log: { ...log.data, live: log.live },
    model: { ...model.data, live: model.live, topic: adaptModelTopic(model.data, model.live) },
    days: { ...days.data, live: days.live && !!days.data.days?.length },
    degree: { ...degree.data, live: degree.live && !!degree.data.terms },
    goals: { ...goals.data, live: goals.live && !!goals.data.goals, scopes: Array.isArray(catalog) ? catalog : [] },
    today: { step: today.data.step ?? null, live: today.live },
    proposals: { list: proposals.data, live: proposals.live },
    exams: { list: calendar.data.exams ?? [], today: calendar.data.today ?? null, live: calendar.live },
    live: week.live || semester.live || past.live || log.live || model.live || days.live || degree.live,
  }
}

/** A free time or a class time for the planner (POST /api/calendar/student/{sid}/slots). weekday 0 is Monday
 *  (calendar_research.WEEKDAYS); minutes are from midnight. */
export const addSlot = (slot: { kind: 'free' | 'class'; weekday: number; start_minute: number; end_minute: number; course_id?: string }) =>
  post(`/api/calendar/student/${sid()}/slots`, slot)

/** Ask again after a change (a goal switch, a put-back, an exam added) and put the answer in the store. */
export async function reloadPlan() {
  const live = await loadPlan()
  applyLive(live)
  return live
}

/** Saves the CGPA on the student's record (POST /profile) and re-reads the plan, so it is still there after a reload.
 *  Live only: a blocked answer (200 with `error`) counts as a failure. In the sample view it only sets the page. */
export async function saveCgpa(n: number): Promise<'saved' | 'sample'> {
  if (!plan.live?.live) { plan.cgpa = n; return 'sample' }
  const r = await post<{ error?: string } | undefined>(`/api/students/${sid()}/profile`, { cgpa: n })
  if (r && typeof r === 'object' && 'error' in r) throw new Error(String(r.error))
  await reloadPlan()
  return 'saved'
}

/** The live plan-log entry for a version, or undefined when the log call failed or has no such version (sample versions). */
export function liveEntry(log: (PlanLogResponse & { live?: boolean }) | null | undefined, version: number): PlanLogEntry | undefined {
  return log?.live ? log.entries?.find((e) => e.version === version) : undefined
}

/** POSTs only for a version from the LIVE plan-log that the backend says can be put back; otherwise null (screen stays local). */
export function putBack(log: Parameters<typeof liveEntry>[0], version: number) {
  const e = liveEntry(log, version)
  return e?.can_put_back === true ? post(`/api/students/${sid()}/plan-log/${version}/put-back`) : null
}
/** POSTs only for a version from the LIVE plan-log; otherwise null (screen stays local). */
export function objectTo(log: Parameters<typeof liveEntry>[0], version: number, note?: string) {
  return liveEntry(log, version) ? post(`/api/students/${sid()}/plan-log/${version}/object`, { note }) : null
}
export const approvePlanProposal = (id: number) => post(`/api/students/${sid()}/proposals/${id}/approve`)
export const declinePlanProposal = (id: number) => post(`/api/students/${sid()}/proposals/${id}/decline`, { reason: 'something_else' })
/** Changes the lead goal. The server rebuilds the plan around it; a goal no valid plan can meet comes back blocked. */
export const switchGoal = (goalId: string) => post<{ changed?: boolean }>(`/api/students/${sid()}/goal`, { goal_id: goalId })
export const addExam = (courseId: string, examDate: string) => post(`/api/calendar/student/${sid()}/exams`, { exam_date: examDate, course_id: courseId })
export const deleteExam = (id: string) => api(`/api/calendar/student/${sid()}/exams/${id}`, { method: 'DELETE' })

let stepAsk = 0
/** The step for another amount of time (the 5, 10 or 30 minute pick on Today); the latest pick wins. */
export async function reloadStep(minutes: number) {
  const mine = ++stepAsk
  const r = await liveOr(() => get<{ step?: { topic?: string; topic_name?: string; reason_words?: string; why?: string; minutes?: number } | null }>(`/api/students/${sid()}/today?minutes=${minutes}`), {}, 'today')
  if (mine === stepAsk && r.live && plan.live) plan.live = { ...plan.live, today: { step: r.data.step ?? null, live: true } }
}
