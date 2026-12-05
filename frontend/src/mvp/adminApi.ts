/**
 * Admin's live calls, all through the shared client (`@/api/client`), so a refusal reaches the screen with its status
 * instead of turning into "backend off". AdminLive.tsx and AdminScreen.tsx read everything live from here.
 */
import { useCallback, useEffect, useState } from 'react'
import { ApiError, api, get, liveOr, post } from '@/api/client'

export interface AdminStudent { id: string; label: string; tag?: string }
export interface AdminStudents { default?: string; students: AdminStudent[] }

export interface Status {
  llm: { model: string | null }
  engine?: { preset: string; proof_rule: string }
  budget?: Record<string, unknown>
  degraded?: Record<string, unknown>
  failed_jobs?: unknown[]
  students?: { id: string; day: number; version: number }[]
}
export interface FlagRow { student_id: string; question_id: string; reason: string | null; note: string | null; status: 'held' | 'cleared' | 'review_only'; created_at: string }
export interface FeedbackRow { student_id: string; version: number; verdict: string; reason: string | null; updated_at: string }
export interface Call { id: number; created_at?: string; call_type: string; model: string; ok: boolean; latency_ms: number | null; input_tokens: number | null; output_tokens: number | null; cost_usd: number | null }

/** GET /api/admin/students: already { default, students: [{ id, label, tag }] }. */
export const students = () => get<AdminStudents>('/api/admin/students')
export const status = () => get<Status>('/api/admin/status')
export const flags = () => get<{ flags: FlagRow[]; held: number }>('/api/admin/flags')
export const feedback = () => get<{ summary: Record<string, unknown>; rows: FeedbackRow[] }>('/api/admin/feedback')
/** Clears the question for every student who flagged it (flags.py keys it by question id only). */
export const clearFlag = (questionId: string) => post<{ ok: boolean; cleared_for?: unknown }>(`/api/admin/flags/${encodeURIComponent(questionId)}/clear`)
/** Destructive on the shared database: only the Reset button's "Yes" calls it. */
export const reset = () => post<Record<string, unknown>>('/api/admin/reset')

export const liveStudents = (sample: AdminStudents) => liveOr(students, sample, 'admin students')

const isJson = (body: string) => { try { JSON.parse(body); return true } catch { return false } }
/** Nothing usable answered: the fetch failed; a gateway said the backend is unreachable (502, 503, 504); or a 500 with a
 *  plain-text body, which is how the Next dev proxy answers when uvicorn is down (proxy-request.js) and also how an
 *  uncaught backend crash looks, so the two can't be told apart. */
export const isOff = (e: unknown) => !(e instanceof ApiError) || [502, 503, 504].includes(e.status) || (e.status === 500 && !isJson(e.body))
/** What to show for a failed call: the backend's own refusal and status, or "off" when nothing answered. */
export function errorText(e: unknown): string {
  if (e instanceof ApiError && !isOff(e)) {
    let detail = ''
    try {
      const d = (JSON.parse(e.body) as { detail?: unknown }).detail
      detail = typeof d === 'string' ? d : d ? JSON.stringify(d) : ''
    } catch { /* not JSON */ }
    return `The backend answered ${e.status}${detail ? `: ${detail}` : '.'}`
  }
  return 'Backend off or crashed, so this part is empty.'
}

/* ── C47: recent model calls ── */

/** Newest first. Works on whatever order the route sends, so it stays right once lab.py orders by id DESC itself. */
export const newestFirst = (rows: Call[]) => [...rows].sort((a, b) => b.id - a.id)
/** The newest `n` calls today: ask for the last id, then the calls after (last − n). `/calls?limit=n` alone returns
 *  the OLDEST n (lab.py orders by id ASC). The rows still carry full prompts until the lab.py patch lands. */
export async function recentCalls(n = 30): Promise<Call[]> {
  const { id } = await get<{ id: number }>('/api/admin/lab/last-call')
  if (!id) return []
  return newestFirst(await get<Call[]>(`/api/admin/lab/calls?after=${Math.max(0, id - n)}&limit=${n}`))
}

/* ── live student rows: readiness and plan changes from existing routes ── */

export interface RowStats { readiness: number | null; changes: number }
interface Readiness { proven_share: number; has_topic_map: boolean }
interface Journey { counts?: { changes?: number }; version?: number }
/** Readiness from GET /api/admin/lab/readiness (null when the goal has no topic map, so 0% would be a lie), plan
 *  changes from GET /api/admin/journey/{sid} (`counts.changes`: plan versions after the first). */
export async function rowStats(id: string): Promise<RowStats> {
  const [r, j] = await Promise.all([
    get<Readiness>(`/api/admin/lab/readiness?student_id=${encodeURIComponent(id)}`),
    get<Journey>(`/api/admin/journey/${encodeURIComponent(id)}`)
  ])
  return { readiness: r.has_topic_map ? Math.round(r.proven_share * 100) : null, changes: j.counts?.changes ?? Math.max(0, (j.version ?? 1) - 1) }
}

/* ── the time machine: /api/admin/time runs a student forward on throwaway copies ── */

export interface SimPersona { id: string; name: string; plain: string }
export interface Scenario { id: string; state: string; day: number; days: number; progress?: number; persona_name?: string; line?: string; error?: string | null; students?: { ids?: string[] } }
export const simPersonas = () => get<{ personas: SimPersona[] }>('/api/admin/time/personas')
export const scenarios = () => get<{ line: string; scenarios: Scenario[] }>('/api/admin/time/scenarios')
export const scenario = (id: string) => get<Scenario>(`/api/admin/time/scenarios/${encodeURIComponent(id)}`)
/** Always one named student: the route's default is the whole cohort. */
export function startScenario(student: string, persona: string, days: number) {
  if (!student) return Promise.reject(new Error('no student'))
  return post<Scenario>('/api/admin/time/scenarios', { students: [student], persona, days })
}
export const deleteScenario = (id: string) => api<{ deleted: string; line: string }>(`/api/admin/time/scenarios/${encodeURIComponent(id)}`, { method: 'DELETE' })

/* ── one read, with its state ── */

export type Live<T> = { state: 'loading' } | { state: 'ok'; data: T } | { state: 'error'; error: string }
export function useLive<T>(load: () => Promise<T>): Live<T> & { reload: () => Promise<void> } {
  const [v, setV] = useState<Live<T>>({ state: 'loading' })
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const reload = useCallback(async () => {
    try { setV({ state: 'ok', data: await load() }) } catch (e) { setV({ state: 'error', error: errorText(e) }) }
  }, [])
  useEffect(() => { void reload() }, [reload])
  return { ...v, reload }
}
