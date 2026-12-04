import { get, post, sid, liveOr } from '@/api/client'
import { DAYS, type Day, type ProofState } from './data'

export type WeekResponse = { version?: number; budget_minutes?: number; minutes?: number; blocks?: Array<{ topic?: string; topic_name?: string; minutes?: number; items?: Array<{ id: string; done?: boolean }> }> }
export type SemesterResponse = { version?: number; goal_id?: string; goal?: string; semesters?: unknown[] }
export type PastResponse = { weeks?: unknown[] }
export type PlanLogEntry = { version?: number; can_put_back?: boolean } & Record<string, unknown>
export type PlanLogResponse = { entries?: PlanLogEntry[]; next_before?: number | null }
export type ModelResponse = { topics?: Array<{ topic: string; name?: string; state: ProofState; bar?: unknown }> }

/** Live numbers only when /plan/week answered; otherwise undefined, so the screen keeps its sample values (never "0 min"). */
export function adaptWeek(raw: WeekResponse, live: boolean, sample: Day[] = DAYS) {
  const num = (n: unknown) => (live && typeof n === 'number' ? n : undefined)
  return { live, days: sample, minutes: num(raw.minutes), budget_minutes: num(raw.budget_minutes), blocks: raw.blocks ?? [] }
}

/** The topic the student is at: the model's first topic, by its readable name. Null when the call failed. */
export function adaptModelTopic(raw: ModelResponse, live: boolean): string | null {
  const t = live ? raw.topics?.[0] : undefined
  return t ? (t.name ?? t.topic) : null
}

export type LivePlan = Awaited<ReturnType<typeof loadPlan>>

export async function loadPlan() {
  const student = sid()
  const [week, semester, past, log, model] = await Promise.all([
    liveOr(() => get<WeekResponse>(`/api/students/${student}/plan/week`), {}, 'plan/week'),
    liveOr(() => get<SemesterResponse>(`/api/students/${student}/plan/semester`), {}, 'plan/semester'),
    liveOr(() => get<PastResponse>(`/api/students/${student}/plan/past`), { weeks: [] }, 'plan/past'),
    liveOr(() => get<PlanLogResponse>(`/api/students/${student}/plan-log`), { entries: [] }, 'plan-log'),
    liveOr(() => get<ModelResponse>(`/api/students/${student}/model`), { topics: [] }, 'model'),
  ])
  return {
    week: adaptWeek(week.data, week.live),
    semester: semester.data, past: past.data, log: { ...log.data, live: log.live },
    model: { ...model.data, live: model.live, topic: adaptModelTopic(model.data, model.live) },
    live: week.live || semester.live || past.live || log.live || model.live,
  }
}

// GAP: putBack/objectTo are not called yet; Sheets keeps put-back/object local until the Version cards come from the live plan-log.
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
