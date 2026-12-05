import { get, post, sid } from '@/api/client'
import type { MockQ } from './arena'

export interface MockEnvelope { minutes?: number; questions?: Array<Record<string, unknown>>; ready?: boolean; why?: string }
export interface MockAnswer { item_id: string; response: number | string | null; hints?: number; shown?: boolean }

/** The live mock as the screen's MockQ list. The screen only has option buttons, so only questions with options are kept. */
// GAP: numeric (typed-answer) and msq (pick-several) mock questions are dropped: the Arena mock only has single-pick
// buttons (frontend). An msq posted as one index would be graded wrong as exam evidence.
export function toMockQuestions(input: MockEnvelope | null | undefined, fallback: MockQ[]): MockQ[] {
  const rows = (input?.questions ?? []).filter(
    (row) => (row.format == null || row.format === 'mcq') && Array.isArray(row.options) && row.options.length > 0
  )
  if (!rows.length) return fallback
  const mapped = rows.map((row, index): MockQ => {
    const sources = Array.isArray(row.sources) ? (row.sources as Array<{ label?: unknown }>) : []
    return {
      id: String(row.item_id ?? row.id ?? `live-${index}`),
      skill: String(row.topic_name ?? row.topic ?? row.skill ?? 'Practice'),
      q: String(row.text ?? row.stem ?? row.q ?? ''),
      options: (row.options as unknown[]).map(String),
      // The server keeps the key until the test is submitted; gradeMock() fills in the real answer.
      right: typeof row.right === 'number' ? row.right : -1,
      why: String(row.why ?? ''),
      source: String(sources[0]?.label ?? row.source ?? 'Backend mock')
    }
  })
  return mapped.every((q) => q.q && q.options.length) ? mapped : fallback
}

export interface MockResult { item_id: string; correct: boolean; answer?: string | null; solution?: string | null; topic_name?: string }
export interface MockMissed { item_id: string; answer?: string | null; solution?: string | null }
export interface MockGrading { results?: MockResult[]; missed?: MockMissed[]; right?: number; of?: number }

/** The option index the server's answer text names: "B. text" (grading.answer_text), else the option with that text. */
function answerIndex(answer: string | null | undefined, options: string[]): number {
  if (!answer) return -1
  const letter = /^([A-H])\. /.exec(answer)
  if (letter) return letter[1]!.charCodeAt(0) - 65
  return options.findIndex((o) => o.trim() === answer.trim())
}

/**
 * Put the server's grading into each question's `right`, so the screen's local marking (answers[id] === right) agrees
 * with POST /mock/answers. `correct` is the truth: right = the pick when correct, else the index the answer names.
 */
export function gradeMock(qs: MockQ[], answers: Record<string, number | null | undefined>, grading: MockGrading | null | undefined): MockQ[] {
  const byId = new Map((grading?.results ?? []).map((r) => [r.item_id, r]))
  return qs.map((q) => {
    const r = byId.get(q.id)
    // Unanswered items have no result; the server sends their key under `missed` once the test is handed in.
    if (!r) {
      const m = (grading?.missed ?? []).find((x) => x.item_id === q.id)
      return m ? { ...q, right: answerIndex(m.answer, q.options), why: m.solution ?? q.why } : q
    }
    const pick = answers[q.id]
    let right = answerIndex(r.answer, q.options)
    if (r.correct && typeof pick === 'number') right = pick
    if (!r.correct && right === pick) right = -1 // never mark a wrong pick as right
    return { ...q, right, why: r.solution ?? q.why }
  })
}

export const fetchMock = () => get<MockEnvelope>(`/api/students/${encodeURIComponent(sid())}/mock`)
export const submitMock = (answers: MockAnswer[], seconds: number) => post<Record<string, unknown>>(`/api/students/${encodeURIComponent(sid())}/mock/answers`, { answers, seconds })
export const rapidNext = () => post<Record<string, unknown>>(`/api/engine2/${encodeURIComponent(sid())}/rapid-fire/next`)
export const rapidAnswer = (body: { item_id: string; response?: number | string | null; dont_know?: boolean; seconds?: number }) => post<Record<string, unknown>>(`/api/engine2/${encodeURIComponent(sid())}/rapid-fire/answer`, body)

