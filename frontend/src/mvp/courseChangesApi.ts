import { ApiError, get, post } from '@/api/client'
import { refusalLines, type ChangeSet } from './courseChanges'

export interface Preview {
  title?: string
  warnings?: unknown[]
  mapping?: unknown
  planner?: { students_to_replan?: unknown[] | number; moved?: unknown[] | number }
}
export interface Replan { student_id?: string; sid?: string; status?: string; error?: string }
export interface Applied { id: number; applied_at?: string; follow_up?: unknown }
export interface HistoryRow { id: number; title: string; status: string; applied_at?: string }
export interface CourseHit { code: string; name: string; credits: number | null }

/** Every graph's changes: real courses live in cs, me and common, so a cs-only list hid most of them. */
export const history = () => get<HistoryRow[]>('/api/admin/course-changes')
/** The graph a course lives in (cs, me or common). The backend refuses an edit sent to another graph. */
export const courseGraph = (code: string) => get<{ graph: string | null }>(`/api/admin/lab/course-topics?code=${encodeURIComponent(code)}`).then((r) => r.graph)
/** An edit or move goes to the picked course's own graph; an added course stays in the set's graph. */
export const inGraph = (cs: ChangeSet, graph: string | null | undefined): ChangeSet => (graph ? { ...cs, graph } : cs)
export const preview = (cs: ChangeSet) => post<Preview>('/api/admin/course-changes/preview', cs)
export const apply = (cs: ChangeSet) => post<Applied>('/api/admin/course-changes/apply', cs)
export const revert = (id: number) => post<unknown>(`/api/admin/course-changes/${id}/revert`)
export const lookupCourses = (q: string) => get<{ rows: CourseHit[] }>(`/api/admin/lookup/courses?q=${encodeURIComponent(q)}`)

/** Lines to show for a failed call. status 0 / non-ApiError means the backend is unreachable. */
export function errorLines(e: unknown): string[] {
  if (e instanceof ApiError) {
    let detail: unknown = `Something went wrong (${e.status}).`
    try { detail = (JSON.parse(e.body) as { detail?: unknown }).detail ?? detail } catch { /* not JSON */ }
    return refusalLines(detail)
  }
  return ['Backend is off.']
}

/** Replans from the apply receipt. The backend sends follow_up.replans as { studentId: { status, version, error } }. */
export function replansOf(f: unknown): Replan[] {
  const raw = Array.isArray(f) ? f : (f as { replans?: unknown } | null)?.replans
  if (Array.isArray(raw)) return raw as Replan[]
  if (raw && typeof raw === 'object') {
    return Object.entries(raw as Record<string, Omit<Replan, 'student_id'>>).map(([student_id, r]) => ({ ...r, student_id }))
  }
  return []
}
