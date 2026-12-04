import { api, get, liveOr, post, sid } from '@/api/client'
import type { Item } from './script'

export interface Draft { id: string; student_id?: string | null; next_step?: string; [key: string]: unknown }

export const startDraft = () => post<Draft>('/api/onboarding')
export const options = () => get<Record<string, unknown>>('/api/onboarding/options')
export const draft = (id: string) => get<Draft>(`/api/onboarding/${encodeURIComponent(id)}`)
export const saveStep = (id: string, step: string, value: Record<string, unknown>) =>
  api<{ saved: string; next_step: string }>(`/api/onboarding/${encodeURIComponent(id)}`, { method: 'PATCH', json: { step, value } })
export const nextCheck = (id: string) => post<Record<string, unknown>>(`/api/onboarding/${encodeURIComponent(id)}/check/next`)
export const answerCheck = (id: string, value: { item_id: string; response?: number | string | number[] | null; dont_know?: boolean; seconds?: number }) =>
  post<Record<string, unknown>>(`/api/onboarding/${encodeURIComponent(id)}/check/answer`, value)
export const skipCheck = (id: string) => post<Record<string, unknown>>(`/api/onboarding/${encodeURIComponent(id)}/check/skip`)
export const askGuide = (id: string, text: string, step?: string) => post<Record<string, unknown>>(`/api/onboarding/${encodeURIComponent(id)}/ask`, { text, step })
export const guide = (id: string, step: string, text: string) => post<Record<string, unknown>>(`/api/onboarding/${encodeURIComponent(id)}/guide`, { step, text })
export const finish = (id: string) => post<{ student_id: string; reveal?: unknown }>(`/api/onboarding/${encodeURIComponent(id)}/finish`)

/** Adapt the backend's public question shape to the riff's existing diagnostic item. */
export function toCheckItem(raw: Record<string, unknown>): Item | null {
  const options = Array.isArray(raw.options) ? raw.options.map((option) => {
    if (typeof option === 'string') return option
    if (option && typeof option === 'object') {
      const row = option as Record<string, unknown>
      return String(row.label ?? row.name ?? row.text ?? row.value ?? '')
    }
    return String(option ?? '')
  }).filter(Boolean) : []
  const ask = String(raw.text ?? raw.stem ?? '')
  const itemId = String(raw.item_id ?? '')
  if (!itemId || !ask || options.length === 0) return null
  return { skill: itemId, subject: String(raw.subject ?? 'Onboarding check'), source: 'Backend onboarding check', ask, options, right: '' }
}

export const liveOptions = (sample: Record<string, unknown>) => liveOr(options, sample, 'onboarding options')

/** Persist the returned student id for the rest of the app. */
export function rememberStudent(result: { student_id?: string | null }) {
  if (result.student_id && typeof window !== 'undefined') localStorage.setItem('funda.sid', result.student_id)
  return result.student_id ?? sid()
}
