import { get, post, sid } from '@/api/client'
import type { MockQ } from './arena'

export interface MockEnvelope { minutes?: number; questions?: Array<Record<string, unknown>>; ready?: boolean; why?: string }
export interface MockAnswer { item_id: string; response: number | string | null; hints?: number; shown?: boolean }

export function toMockQuestions(input: MockEnvelope | null | undefined, fallback: MockQ[]): MockQ[] {
  const rows = input?.questions ?? []
  if (!rows.length) return fallback
  const mapped = rows.map((row, index): MockQ => {
    const options = Array.isArray(row.options) ? row.options.map(String) : []
    return {
      id: String(row.item_id ?? row.id ?? `live-${index}`),
      skill: String(row.topic ?? row.skill ?? 'Practice'),
      q: String(row.text ?? row.stem ?? row.q ?? ''),
      options,
      right: typeof row.right === 'number' ? row.right : 0,
      why: String(row.why ?? 'Marked by the backend.'),
      source: String(row.source ?? 'Backend mock')
    }
  })
  return mapped.every((q) => q.q && q.options.length) ? mapped : fallback
}

export const fetchMock = () => get<MockEnvelope>(`/api/students/${encodeURIComponent(sid())}/mock`)
export const submitMock = (answers: MockAnswer[], seconds: number) => post<Record<string, unknown>>(`/api/students/${encodeURIComponent(sid())}/mock/answers`, { answers, seconds })
export const rapidNext = () => post<Record<string, unknown>>(`/api/engine2/${encodeURIComponent(sid())}/rapid-fire/next`)
export const rapidAnswer = (body: { item_id: string; response?: number | string | null; dont_know?: boolean; seconds?: number }) => post<Record<string, unknown>>(`/api/engine2/${encodeURIComponent(sid())}/rapid-fire/answer`, body)

