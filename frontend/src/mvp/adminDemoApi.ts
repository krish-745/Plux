/**
 * Admin, decision 3 and 1a: the demo students, one student's plan / to-dos / Arena, and the Adobe cases that save.
 * Every call goes to an existing route (prototype/api: admin_edit.py, lab.py, course_changes.py, levers_router.py,
 * main.py); this file only shapes what comes back. The pure parts (planDiff, demoIds, blockedOf) have tests.
 */
import { ApiError, api, get, post } from '@/api/client'
import { DEMO_STUDENTS } from '@/api/demoStudents'

const enc = encodeURIComponent

/* ── the demo students: GET /api/demo/students when the backend has it, else the frontend's one list ── */
/** Ids from whatever shape the route sends: ['N01', …], [{ id }], or { students: [...] }. Empty when it sends none. */
export function demoIds(raw: unknown): string[] {
  const list = Array.isArray(raw) ? raw : (raw as { students?: unknown[] } | null)?.students
  if (!Array.isArray(list)) return []
  return list.map((x) => (typeof x === 'string' ? x : (x as { id?: unknown; student_id?: unknown })?.id ?? (x as { student_id?: unknown })?.student_id)).filter((x): x is string => typeof x === 'string')
}
export async function loadDemoIds(): Promise<string[]> {
  try {
    const ids = demoIds(await get<unknown>('/api/demo/students'))
    if (ids.length) return ids
  } catch { /* not on this backend yet */ }
  return [...DEMO_STUDENTS]
}

/* ── one student ── */
export interface Snapshot {
  student_id: string
  version: number
  weekly_hours: number | null
  readiness?: { goal?: string; goal_id?: string; topics?: number; proven?: number; proven_share?: number } | null
  plan: {
    goal_id?: string
    semesters?: Record<string, string[]>
    standing?: { cpi?: number | null; level?: string; line?: number | null } | null
    week?: { minutes?: number; budget_minutes?: number; blocks?: { micro?: string; course?: string; reason?: string }[] } | null
    excluded?: unknown
  }
}
export interface Todo { id: number | string; kind?: string; status?: string; title?: string; action?: string; minutes?: number; by?: string; why?: { card?: string; goal?: string } }
export interface Todos { status?: string; own?: Todo[]; coming_up?: Todo[] }
export interface ArenaHome { goal: string | null; goal_id: string | null; levels: Record<string, { level: number; why: string }>; played: { id: string; title: string; state: string; headline: string; at: string }[]; solo?: { alone: number; tried: number }; upcoming?: { name: string | null; days: number } | null }
export interface LogEntry { version: number; what?: string; why?: string; who?: string; origin?: string; effects?: string[]; status?: string }

export const snapshot = (sid: string) => get<Snapshot>(`/api/admin/lab/snapshot?student_id=${enc(sid)}`)
export const todos = (sid: string) => get<Todos>(`/api/students/${enc(sid)}/todos`)
export const makeTodos = (sid: string) => post<Todos>(`/api/students/${enc(sid)}/todos/refresh`)
export const arenaHome = (sid: string) => get<ArenaHome>(`/api/students/${enc(sid)}/arena`)
/** The newest plan-log entry (the route's order isn't promised, so the highest version wins). */
export const lastLog = (sid: string) => get<{ entries?: LogEntry[] }>(`/api/students/${enc(sid)}/plan-log`)
  .then((r) => [...(r.entries ?? [])].sort((a, b) => b.version - a.version)[0] ?? null)

/* ── the cases that save ── */
export interface StudentRow { id: string; cgpa?: number | null; remaining_open_electives?: number | null; weekly_hours?: number | null }
/** The student's row from GET /api/students: today's CGPA and elective slots, which the snapshot doesn't carry. */
export const studentRow = (sid: string) => get<StudentRow[]>('/api/students').then((l) => l.find((x) => x.id === sid) ?? null)
export interface EditResult { ok?: boolean; message?: string; replans?: { student?: string; status?: string; version?: number }[] }
export const editProfile = (sid: string, body: { weekly_hours_available?: number; remaining_open_electives?: number; goal_id?: string }) =>
  api<EditResult>(`/api/admin/edit/student/${enc(sid)}`, { method: 'PATCH', json: body })
export const setCgpa = (sid: string, cgpa: number) => post<Record<string, unknown>>(`/api/students/${enc(sid)}/profile`, { cgpa })
export const editScore = (sid: string, eventId: number, score: number) => post<EditResult>('/api/admin/edit/score', { student_id: sid, event_id: eventId, score })
export const simWeek = (sid: string) => post<{ answered?: number; version_to?: number }>(`/api/sim/${enc(sid)}/week`, { quality: 'mixed' })
export const goals = () => get<{ id: string; name: string }[]>('/api/admin/lab/goals')
export interface Answer { key: number; topic: string; correct: boolean | null; day?: number }
export const answers = (sid: string) => get<{ timeline?: ({ kind: string } & Partial<Answer>)[] }>(`/api/admin/journey/${enc(sid)}`)
  .then((j) => (j.timeline ?? []).filter((t) => t.kind === 'answer' && typeof t.key === 'number').map((t) => ({ key: t.key!, topic: t.topic ?? '', correct: t.correct ?? null, day: t.day })))
/** Case 8: a try the planner can't meet. A lever preview (nothing is saved) that answers 409 with the blocked shape. */
export const tryCredits = (sid: string, value: number) => post<unknown>(`/api/engine2/${enc(sid)}/levers/credits`, { value })

export interface Blocked { by: string; rule: string; nearest: string }
/** The blocked shape ({ error: 'blocked', detail: { blocked_by, rule_text, nearest } }) from a body or an ApiError, or null. */
export function blockedOf(x: unknown): Blocked | null {
  let body: unknown = x
  if (x instanceof ApiError) { try { body = JSON.parse(x.body) } catch { return null } }
  const b = body as { error?: string; detail?: unknown } | null
  const d = (b?.error === 'blocked' ? b.detail : (b?.detail as { error?: string; detail?: unknown } | undefined)?.error === 'blocked' ? (b!.detail as { detail?: unknown }).detail : null) as { blocked_by?: string; rule_text?: string; nearest?: string } | null
  if (!d) return null
  return { by: d.blocked_by ?? '', rule: d.rule_text ?? '', nearest: d.nearest ?? '' }
}

/* ── before → after ── */
/** What changed between two snapshots, in short lines: version, hours, goal, standing, the week, courses moved per semester. */
const blocks = (k: number) => `${k} block${k === 1 ? '' : 's'}`
export function planDiff(a: Snapshot | null, b: Snapshot | null): string[] {
  if (!a || !b) return []
  const out: string[] = []
  if (a.version !== b.version) out.push(`Plan version ${a.version} → ${b.version}`)
  if (a.weekly_hours !== b.weekly_hours) out.push(`Hours a week ${a.weekly_hours ?? '—'} → ${b.weekly_hours ?? '—'}`)
  if (a.plan.goal_id !== b.plan.goal_id) out.push(`Goal ${a.plan.goal_id ?? '—'} → ${b.plan.goal_id ?? '—'}`)
  const sa = a.plan.standing, sb = b.plan.standing
  if (sa?.level !== sb?.level || sa?.cpi !== sb?.cpi) out.push(`Standing ${sa?.level ?? '—'} (CGPA ${sa?.cpi ?? '—'}) → ${sb?.level ?? '—'} (CGPA ${sb?.cpi ?? '—'})`)
  const wa = a.plan.week, wb = b.plan.week
  if ((wa?.minutes ?? 0) !== (wb?.minutes ?? 0) || (wa?.blocks?.length ?? 0) !== (wb?.blocks?.length ?? 0))
    out.push(`This week ${wa?.minutes ?? 0} min in ${blocks(wa?.blocks?.length ?? 0)} → ${wb?.minutes ?? 0} min in ${blocks(wb?.blocks?.length ?? 0)}`)
  const topics = (s: Snapshot) => new Set((s.plan.week?.blocks ?? []).map((x) => x.micro).filter(Boolean) as string[])
  const ta = topics(a), tb = topics(b)
  const inW = [...tb].filter((t) => !ta.has(t)), outW = [...ta].filter((t) => !tb.has(t))
  const n = (k: number) => `${k} topic${k === 1 ? '' : 's'}`
  const named = inW.length ? ` (${inW.slice(0, 3).join(', ')}${inW.length > 3 ? '…' : ''})` : ''
  if (inW.length && outW.length) out.push(`${n(inW.length)} came into this week${named}; ${outW.length} moved out`)
  else if (inW.length) out.push(`${n(inW.length)} came into this week${named}`)
  else if (outW.length) out.push(`${n(outW.length)} moved out of this week${tb.size ? `, ${tb.size} stay` : ''}`)
  const semA = a.plan.semesters ?? {}, semB = b.plan.semesters ?? {}
  for (const k of [...new Set([...Object.keys(semA), ...Object.keys(semB)])].sort((x, y) => Number(x) - Number(y))) {
    const ca = new Set(semA[k] ?? []), cb = new Set(semB[k] ?? [])
    const add = [...cb].filter((c) => !ca.has(c)), rem = [...ca].filter((c) => !cb.has(c))
    if (add.length || rem.length) out.push(`Sem ${k}: ${[...add.map((c) => `+${c}`), ...rem.map((c) => `−${c}`)].join(' ')}`)
  }
  return out
}
