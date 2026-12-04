import { get, liveOr, post } from '@/api/client'

export interface AdminStudent { id: string; label: string; tag?: string }
export interface AdminStudents { default?: string; students: AdminStudent[] }
interface BackendStudent { id: string; name?: string | null; goal?: string; readiness?: { proven_share?: number } }
export const students = async (): Promise<AdminStudents> => {
  const rows = await get<BackendStudent[]>('/api/students')
  return { students: rows.map((row) => ({ id: row.id, label: row.name || row.goal || row.id, tag: 'Onboarded' })) }
}
export const status = () => get<Record<string, unknown>>('/api/admin/status')
export const flags = () => get<Record<string, unknown>>('/api/admin/flags')
export const feedback = () => get<Record<string, unknown>>('/api/admin/feedback')
export const clearFlag = (questionId: string) => post<{ ok: boolean }>(`/api/admin/flags/${encodeURIComponent(questionId)}/clear`)
export const reset = () => post<Record<string, unknown>>('/api/admin/reset')

export const liveStudents = (sample: AdminStudents) => liveOr(students, sample, 'admin students')
