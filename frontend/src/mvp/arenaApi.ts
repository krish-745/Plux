import { useEffect, useRef, useState } from 'react'
import { ApiError, api, get, liveOr, post, sid } from '@/api/client'
import { mockSet, type MockQ, type MockSet } from './arena'

const base = () => `/api/students/${encodeURIComponent(sid())}`

/* =====================================================================================
   The live mock (GET /mock, POST /mock/answers)
   ===================================================================================== */

export interface MockEnvelope { minutes?: number; questions?: Array<Record<string, unknown>>; ready?: boolean; why?: string | null; practised?: number; needs?: number }
export interface MockAnswer { item_id: string; response: number | string | null; hints?: number; shown?: boolean }

/** A mock question as the rooms play it: a pick (mcq, options) or a typed number (numeric, no options). */
export interface LiveQ extends MockQ {
  format: 'mcq' | 'numeric'
  /** The server's answer text, once graded ("B. text" or "14"). */
  answer?: string | null
}
/** What the student gave: an option index for a pick, the typed text for a number. */
export type Picks = Record<string, number | string | undefined>

export const asLive = (qs: MockQ[]): LiveQ[] => qs.map((q) => ({ ...q, format: 'mcq' }))

/** Whether a pick counts as answered: a typed blank doesn't. */
export const given = (v: number | string | undefined | null) => (typeof v === 'string' ? v.trim() !== '' : v != null)

/**
 * The live mock as the room's questions. Picks (mcq) and typed numbers (numeric) are kept.
 * GAP: msq (pick several) items are dropped: neither room has a pick-several control yet (frontend). The server grades
 * only what is posted, so a dropped item is simply not asked.
 */
export function toMockQuestions(input: MockEnvelope | null | undefined): LiveQ[] {
  const rows = (input?.questions ?? []).filter((row) => {
    const f = row.format ?? 'mcq'
    if (f === 'numeric') return true
    return f === 'mcq' && Array.isArray(row.options) && row.options.length > 0
  })
  return rows
    .map((row, index): LiveQ => {
      const sources = Array.isArray(row.sources) ? (row.sources as Array<{ label?: unknown }>) : []
      const numeric = row.format === 'numeric'
      return {
        id: String(row.item_id ?? row.id ?? `live-${index}`),
        skill: String(row.topic_name ?? row.topic ?? row.skill ?? 'Practice'),
        q: [row.stem, row.text ?? row.q].filter((s) => typeof s === 'string' && s.trim()).join('\n\n'),
        options: numeric ? [] : (row.options as unknown[]).map(String),
        format: numeric ? 'numeric' : 'mcq',
        // The server keeps the key until the test is submitted; gradeMock() fills in the real answer.
        right: typeof row.right === 'number' ? row.right : -1,
        why: String(row.why ?? ''),
        source: String(sources[0]?.label ?? row.source ?? 'Backend mock')
      }
    })
    .filter((q) => q.q)
}

export interface LiveMock {
  /** The set this room plays (title, window). For the live mock, `mins` is the server's clock. */
  set: MockSet
  qs: LiveQ[]
  /** True only when these are the server's questions: only then is anything posted. */
  live: boolean
  /** Why the live mock is closed (GET /mock `why`), when the server said so. */
  why: string | null
  loading: boolean
  /** The past-paper room these questions came from (GET /arena/paper/{room}), null for the OA mock. */
  room?: string | null
}

/**
 * C34: only the scheduled mock (`#arena/mock`) is the OA mock (GET /mock, POST /mock/answers, the server's clock).
 * A paper mock (`#arena/mock/os-midsem`) is a past paper on its own route and its own clock (GET /arena/paper/{room},
 * POST .../submit, recorded as practice), so it is never graded against the OA mock's minutes.
 */
export const isLivePaper = (paper?: string) => paper == null || paper === '' || paper === 'oa'
/** The server's past-paper room for a paper mock's hash, or null when there is none. */
const PAPER_ROOM: Record<string, string> = { 'os-midsem': 'osmid' }
export const paperRoom = (paper?: string): string | null => (paper ? (PAPER_ROOM[paper] ?? null) : null)

export interface PaperEnvelope { room?: string; title?: string; minutes: number; questions: Array<Record<string, unknown>>; ready: boolean; why: string | null }
export interface PaperGrading { right: number; of: number; results: Array<{ item_id: string; correct: boolean | null; answer: string | null; answer_index: number; solution: string | null }> }
const paperUrl = (room: string) => `${base()}/arena/paper/${encodeURIComponent(room)}`
export const fetchPaper = (room: string) => get<PaperEnvelope>(paperUrl(room))
/** A paper takes picks only (its route serves mcq): a typed answer or a blank is sent as null. */
export const submitPaper = (room: string, qs: LiveQ[], picks: Picks, seconds: number) =>
  post<PaperGrading>(`${paperUrl(room)}/submit`, {
    answers: qs.map((q) => ({ item_id: q.id, response: typeof picks[q.id] === 'number' ? (picks[q.id] as number) : null })),
    seconds: Math.max(0, Math.round(seconds))
  })
/** The paper's marking in the OA mock's shape, so one grader puts both into the questions. */
export const paperGrading = (out: PaperGrading): MockGrading => ({
  right: out.right,
  of: out.of,
  results: out.results.map((r) => ({ item_id: r.item_id, correct: r.correct === true, answer: r.answer, solution: r.solution, answer_index: r.answer_index }))
})

/**
 * Load the live mock once. The fetched questions apply only until `lock()` (the student pressed Start), so the
 * questions can't change under a running test.
 */
export function useLiveMock(paper?: string): LiveMock & { lock: () => void } {
  const sample = mockSet(paper)
  const room = paperRoom(paper)
  const [state, setState] = useState<LiveMock>(() => ({ set: sample, qs: asLive(sample.qs), live: false, why: null, loading: isLivePaper(paper) || !!room }))
  const locked = useRef(false)
  useEffect(() => {
    let alive = true
    if (room) {
      // a past paper: its own questions and its own minutes; with the server down it stays the sample and posts nothing
      liveOr(() => fetchPaper(room), null, 'arena paper').then(({ data, live }) => {
        if (!alive || locked.current) return
        const qs = live ? toMockQuestions(data) : []
        if (live && data?.ready !== false && qs.length) {
          setState({ set: { ...sample, mins: data?.minutes ?? sample.mins }, qs, live: true, why: null, loading: false, room })
        } else {
          setState((s) => ({ ...s, loading: false, why: live ? (data?.why ?? 'This paper has no questions code can mark yet.') : null }))
        }
      })
      return () => {
        alive = false
      }
    }
    if (!isLivePaper(paper)) return
    liveOr(fetchMock, null, 'arena mock').then(({ data, live }) => {
      if (!alive || locked.current) return
      const qs = live ? toMockQuestions(data) : []
      if (live && data?.ready !== false && qs.length) {
        setState({ set: { ...sample, mins: data?.minutes ?? sample.mins }, qs, live: true, why: null, loading: false })
      } else {
        setState((s) => ({ ...s, loading: false, why: live ? (data?.why ?? 'The live mock has no questions for you yet.') : null }))
      }
    })
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paper])
  return { ...state, lock: () => void (locked.current = true) }
}

/** The answers as POST /mock/answers takes them: an index for a pick, the trimmed text for a number, null for a blank. */
export function mockAnswers(qs: LiveQ[], picks: Picks): MockAnswer[] {
  return qs.map((q) => {
    const v = picks[q.id]
    if (q.format === 'numeric') return { item_id: q.id, response: typeof v === 'string' && v.trim() ? v.trim() : null }
    return { item_id: q.id, response: typeof v === 'number' ? v : null }
  })
}

export interface MockResult { item_id: string; correct: boolean; answer?: string | null; solution?: string | null; topic_name?: string; answer_index?: number }
export interface MockGrading { results?: MockResult[]; right?: number; of?: number; within_time?: boolean; minutes?: number }

/** The option index the server's answer text names: "B. text" (grading.answer_text), else the option with that text. */
function answerIndex(answer: string | null | undefined, options: string[]): number {
  if (!answer) return -1
  const letter = /^([A-H])\. /.exec(answer)
  if (letter) return letter[1]!.charCodeAt(0) - 65
  return options.findIndex((o) => o.trim() === answer.trim())
}

/**
 * Put the server's grading into each question: `right` for a pick (so the option rows mark the same as the server),
 * `answer` for a typed number. `correct` is the truth: right = the pick when correct, else the index the answer names.
 */
export function gradeMock(qs: LiveQ[], picks: Picks, grading: MockGrading | null | undefined): LiveQ[] {
  const byId = new Map((grading?.results ?? []).map((r) => [r.item_id, r]))
  return qs.map((q) => {
    const r = byId.get(q.id)
    // GAP (backend): POST /mock/answers returns no result for a blank, so its answer stays unknown here. The past-paper
    // route does return one (with answer_index), so a paper's blanks show their answer.
    if (!r) return q
    const pick = picks[q.id]
    let right = q.format === 'numeric' ? -1 : typeof r.answer_index === 'number' && r.answer_index >= 0 ? r.answer_index : answerIndex(r.answer, q.options)
    if (q.format === 'mcq' && r.correct && typeof pick === 'number') right = pick
    if (!r.correct && right === pick) right = -1 // never mark a wrong pick as right
    return { ...q, right, answer: r.answer ?? null, why: r.solution ?? q.why }
  })
}

/** Grades by item: the server's for a live mock, null for the sample (marked by its own key). */
export type Grades = Record<string, boolean> | null
export const gradesOf = (grading: MockGrading | null | undefined): Grades =>
  Object.fromEntries((grading?.results ?? []).map((r) => [r.item_id, r.correct === true]))

/** One rule for right: the server's `correct` when it graded the test, else the sample's key. A blank is wrong. */
export function isRight(q: LiveQ, picks: Picks, grades: Grades): boolean {
  if (grades) return grades[q.id] === true
  return q.format === 'mcq' && picks[q.id] === q.right
}
export function markLive(qs: LiveQ[], picks: Picks, grades: Grades) {
  const right = qs.filter((q) => isRight(q, picks, grades)).map((q) => q.id)
  return { right: right.length, of: qs.length, wrong: qs.filter((q) => !right.includes(q.id)).map((q) => q.id) }
}
/** NB-04: after a mock, only the wrong and the flagged answers offer Save. */
export function saveableLive(qs: LiveQ[], picks: Picks, flagged: string[], grades: Grades) {
  const { wrong } = markLive(qs, picks, grades)
  return qs.filter((q) => wrong.includes(q.id) || flagged.includes(q.id))
}
/** MOCK-01 / ADP-10: under 60% opens a short sprint on the weakest skill. */
export function sprintLive(qs: LiveQ[], picks: Picks, grades: Grades) {
  const { right, of, wrong } = markLive(qs, picks, grades)
  if (!of || right / of >= 0.6) return null
  const skill = qs.find((q) => q.id === wrong[0])?.skill ?? qs[0]!.skill
  return { skill, days: 4 }
}
/** The right answer as words: the option for a pick, the server's text for a number, null when nobody knows it. */
export function rightText(q: LiveQ): string | null {
  if (q.format === 'mcq' && q.right >= 0) return q.options[q.right] ?? null
  return q.answer ? q.answer.replace(/^[A-H]\. /, '') : null
}
/** What the student gave, as words. */
export function pickText(q: LiveQ, v: number | string | undefined): string | null {
  if (!given(v)) return null
  return typeof v === 'number' ? (q.options[v] ?? null) : String(v).trim()
}

/** The refusal's own words: FastAPI's `detail`, a string, a 422 list, or an object. */
export function detailOf(body: string): string | null {
  try {
    const d = (JSON.parse(body) as { detail?: unknown }).detail
    if (typeof d === 'string') return d
    if (Array.isArray(d)) return d.map((x) => (x as { msg?: string }).msg ?? '').filter(Boolean).join('; ') || null
    if (d && typeof d === 'object') return String((d as { why?: unknown; status?: unknown }).why ?? (d as { status?: unknown }).status ?? '') || null
  } catch {
    /* not JSON */
  }
  return body.trim().slice(0, 200) || null
}

/** A failed submit, said plainly. The answers stay on screen so the student can try again. */
export function submitError(e: unknown): string {
  if (e instanceof ApiError) {
    const d = detailOf(e.body)
    if (e.status === 409) return `Funda can't mark this mock yet. ${d ?? 'It isn’t open for you.'}`
    if (e.status === 400 || e.status === 403) return `Funda didn't accept these answers. ${d ?? ''} Reload the mock to get the current questions.`.replace('  ', ' ')
    return `Funda couldn't mark it (error ${e.status}).${d ? ` ${d}` : ''} Your answers are still here. Try again.`
  }
  return 'Funda isn’t answering, so nothing was marked. Your answers are still here. Try again.'
}

export const fetchMock = () => get<MockEnvelope>(`${base()}/mock`)
export const submitMock = (answers: MockAnswer[], seconds: number) => post<MockGrading>(`${base()}/mock/answers`, { answers, seconds })

/** Post the live mock, or a past paper to its own route. Refuses a sample: a sample question is never posted. */
export function submitLive(mock: Pick<LiveMock, 'live' | 'qs' | 'room'>, picks: Picks, seconds: number): Promise<MockGrading> {
  if (!mock.live) return Promise.reject(new Error('sample mock: nothing to post'))
  if (mock.room) return submitPaper(mock.room, mock.qs, picks, seconds).then(paperGrading)
  return submitMock(mockAnswers(mock.qs, picks), Math.max(0, Math.round(seconds)))
}

/* =====================================================================================
   Rapid fire (POST /api/engine2/{sid}/rapid-fire/next|answer)
   ===================================================================================== */

export const rapidNext = () => post<Record<string, unknown>>(`/api/engine2/${encodeURIComponent(sid())}/rapid-fire/next`)
export const rapidAnswer = (body: { item_id: string; response?: number | number[] | string | null; dont_know?: boolean; seconds?: number }) =>
  post<RapidVerdict>(`/api/engine2/${encodeURIComponent(sid())}/rapid-fire/answer`, body)

export interface RapidQ { item_id: string; format: 'mcq' | 'msq' | 'numeric'; text: string; options: string[]; topic: string; source: string; live: boolean }
export interface RapidProgress { asked: number; min: number; max: number }
export interface RapidStep { done: boolean; q: RapidQ | null; reason: string; progress: RapidProgress; weekOne: { tested_items?: number; replanned?: boolean } | null }
export interface RapidVerdict { correct: boolean; dont_know: boolean; done: boolean; progress: RapidProgress; answer?: string | null; stop_reason?: string; week_one?: { tested_items?: number; replanned?: boolean } }

/** The next-question envelope as a step. A format the room can't take (or no text) is a GAP, not a guess. */
export function toRapidStep(raw: Record<string, unknown> | null | undefined): RapidStep {
  const progress = (raw?.progress as RapidProgress) ?? { asked: 0, min: 3, max: 8 }
  const weekOne = (raw?.week_one as RapidStep['weekOne']) ?? null
  if (!raw || raw.done) return { done: true, q: null, reason: String(raw?.reason ?? ''), progress, weekOne }
  const q = (raw.question ?? {}) as Record<string, unknown>
  const fmt = String(q.format ?? 'mcq')
  const options = Array.isArray(q.options) ? (q.options as unknown[]).map(String) : []
  const text = [q.stem, q.text].filter((s) => typeof s === 'string' && s.trim()).join('\n\n')
  const sources = Array.isArray(q.sources) ? (q.sources as Array<{ label?: unknown }>) : []
  const topic = (raw.topic ?? {}) as { name?: unknown }
  const format = fmt === 'numeric' || fmt === 'msq' ? fmt : 'mcq'
  // not done: the round goes on, this one question just can't be shown (the room says so and offers a retry)
  if (!q.item_id || !text || (format !== 'numeric' && !options.length)) return { done: false, q: null, reason: 'unreadable', progress, weekOne }
  return { done: false, q: { item_id: String(q.item_id), format, text, options, topic: String(topic.name ?? ''), source: String(sources[0]?.label ?? ''), live: true }, reason: String(raw.reason ?? ''), progress, weekOne }
}

/** Post one rapid-fire answer. Refuses a sample question: nothing about a sample is posted. */
export function answerRapid(q: RapidQ, response: number | number[] | string | null, opts: { dontKnow?: boolean; seconds?: number } = {}) {
  if (!q.live) return Promise.reject(new Error('sample question: nothing to post'))
  const r = typeof response === 'string' ? response.trim() : response
  return rapidAnswer({ item_id: q.item_id, response: opts.dontKnow ? null : r, dont_know: !!opts.dontKnow, seconds: Math.min(3600, Math.max(0, Math.round(opts.seconds ?? 0))) })
}

/* =====================================================================================
   GATE draft mock (/mock/gate): a whole form at once, answers saved by position, then submit
   ===================================================================================== */

export interface Marks { numerator: number; denominator: number }
export interface GateForm { id: string; name: string; label?: string; duration_s: number; max_marks: number; sections: Array<{ name: string; questions: number; marks: number }> }
export interface GateQ { position: number; section: string; format: 'mcq' | 'msq' | 'nat' | string; text: string; options: string[] | null; marks: number }
export interface GateSection { name: string; marks: Marks; max_marks: number; correct: number; wrong: number; unanswered: number }
export interface GateResult { marks: Marks; max_marks: number; correct: number; wrong: number; unanswered: number; sections: GateSection[] }
export interface GateState extends GateForm {
  status: 'ready' | 'in_progress' | 'complete'
  attempt_id?: string
  remaining_s?: number
  responses?: Record<string, number | number[] | string>
  questions?: GateQ[]
  result?: GateResult
  reason?: string
}

export const marksText = (m: Marks | null | undefined) => (!m ? '0' : m.denominator === 1 ? String(m.numerator) : (m.numerator / m.denominator).toFixed(2))

const gate = (form?: string) => `${base()}/mock/gate${form ? `/${encodeURIComponent(form)}` : ''}`
export const gateForms = () => get<GateForm[]>(gate())
export const gateRead = (form: string) => get<GateState>(gate(form))
export const gateStart = (form: string) => post<GateState>(gate(form))
/** One answer, saved at once (PUT). `null` clears it. A number is sent as the typed text (the router's keypad). */
export const gateSave = (form: string, attempt: string, position: number, response: number | number[] | string | null) =>
  api<GateState>(`${gate(form)}/answers/${position}`, { method: 'PUT', json: { attempt_id: attempt, response: typeof response === 'string' ? response.trim() : response } })
export const gateSubmit = (form: string, attempt: string) => post<GateState>(`${gate(form)}/submit`, { attempt_id: attempt })

/* =====================================================================================
   Quant online test (/mock/quant): one step at a time, objective items then the market-making game
   ===================================================================================== */

export interface QuantSection { name: string; modality?: string; questions: number; time_limit_s?: number | null; turns?: number }
export interface QuantState {
  id?: string
  name: string
  label?: string
  sections: QuantSection[]
  status: 'ready' | 'question' | 'market' | 'complete' | 'short_slots' | string
  step?: number
  section?: number
  position?: number
  remaining_s?: number
  question?: { format: string; text: string; options: string[] | null }
  market?: { turn: number; turns: number; inventory: number; inventory_limit: number; tick_size: number; last_fills: unknown[]; example_quote?: { bid: number; ask: number; size: number } }
  objective_scores?: Array<{ name: string; points: number | string; right: number; wrong: number; skipped: number; max_points: number }>
  market_score?: Record<string, unknown>
  /** status short_slots: the slots no checked question fills yet */
  short_slots?: unknown[]
}
export type QuantStep = { type: 'answer'; step: number; response: number | string | null } | { type: 'quote'; step: number; bid: number; ask: number; size: number }

const quant = (form?: string) => `${base()}/mock/quant${form ? `/${encodeURIComponent(form)}` : ''}`
export const quantForms = () => get<QuantState[]>(quant())
export const quantRead = (form: string) => get<QuantState>(quant(form))
export const quantStart = (form: string) => post<QuantState>(quant(form))
export const quantAct = (form: string, step: QuantStep) => post<QuantState>(`${quant(form)}/action`, step)
/** A form the student can start: only a full one (a short form lists its missing slots instead). */
export const quantPlayable = (f: QuantState) => f.status !== 'short_slots'

/** A refusal from any of the rooms' writes, in the server's words. */
export function writeError(e: unknown): string {
  if (e instanceof ApiError) {
    const d = detailOf(e.body)
    return `Not saved (error ${e.status}).${d ? ` ${d}` : ''}`
  }
  return 'Not saved: Funda isn’t answering. Try again.'
}

/* =====================================================================================
   The Arena record (GET /arena) and the practice desk (GET /arena/practice/{room}, .../check, .../finish,
   POST /api/items/{id}/hint). The v1 page reads the same routes (riffs/arena/v1/api.ts).
   ===================================================================================== */

export interface ArenaRun { id: string; room: string; title: string; state: string; headline: string; at: string }
export const fetchArena = () => get<{ played?: ArenaRun[] }>(`${base()}/arena`)

/** "Today", "Yesterday", "3 days ago" from a run's own time. */
export function whenSaid(iso: string, now = Date.now()): string {
  const days = Math.floor((now - new Date(iso).getTime()) / 86_400_000)
  if (!Number.isFinite(days) || days <= 0) return 'Today'
  if (days === 1) return 'Yesterday'
  if (days < 14) return `${days} days ago`
  return `${Math.floor(days / 7)} weeks ago`
}

/** The server's record as Past results, newest first. A run still open (`live`) isn't a result yet. */
export function toPastResults(played: ArenaRun[] | undefined): Array<{ id: string; room: string; title: string; when: string; state: 'done'; agreed: string }> {
  return (played ?? [])
    .filter((r) => r.state !== 'live')
    .slice()
    .reverse()
    .map((r) => ({ id: r.id, room: r.room, title: r.title, when: whenSaid(r.at), state: 'done' as const, agreed: r.state === 'counted' ? r.headline : `${r.headline} Practice.` }))
}

export interface DeskQ { item_id: string; text: string; stem: string | null; options: string[]; skill: string; source: string }
export interface DeskCheck { item_id: string; correct: boolean | null; shown: boolean; answer: string | null; answer_index: number; solution: string | null }
export interface DeskTry { item_id: string; response: number | null; shown: boolean; hints: number }
const desk = (room: string) => `${base()}/arena/practice/${encodeURIComponent(room)}`
export const fetchDesk = (room: string) => get<{ room: string; title: string; questions: DeskQ[] }>(desk(room))
/** One answer (or a reveal, `shown`), graded on the server. Only the fields its model takes: an int or null. */
export const checkDesk = (room: string, item_id: string, response: number | null, shown: boolean) =>
  post<DeskCheck>(`${desk(room)}/check`, { item_id, response: shown ? null : response, shown })
export const finishDesk = (room: string, tries: DeskTry[]) =>
  post<{ alone: number; tried: number; solo: { alone: number; tried: number } }>(`${desk(room)}/finish`, {
    tries: tries.map((t) => ({ item_id: t.item_id, response: t.shown ? null : t.response, shown: t.shown, hints: Math.max(0, Math.min(3, t.hints)) }))
  })
/* The desk on the core loop (P1_PRACTISE unset): one question at a time through the loop's own routes. */
export type LoopMode = 'practice' | 'confirm' | 'review' | 'review_confirm'
export interface LoopDesk { room: string; title: string; loop: true; n: number; topics: Array<{ topic: string; name: string }>; next_topic: string | null }
/** What the student gave: a pick (mcq), picks (msq), or a typed number (numeric). */
export type LoopGiven = number | number[] | string | null
export interface LoopQuestion { item_id: string; text: string; stem: string | null; options: string[] | null; format?: string; source?: string; sources?: Array<{ label?: string }> }
export interface LoopAsk { attempt_id: string | null; topic: string; mode: LoopMode; reason: string | null; hints: number; tries: number; retry: boolean; question: LoopQuestion | null }
export interface LoopResult {
  attempt_id: string; topic: string; mode: LoopMode
  correct: boolean | null; retry: boolean; final: boolean; shown: boolean; recorded: boolean; certified: boolean
  answer?: string | null; solution?: string | null; hints?: number
  state?: { status: string; mastery_score: number } | null
  proven_now?: Array<{ id: string; name: string }>
}
/** The loop desk, or null when this desk is the fixed set (the server says 409 under P1_PRACTISE=blocks, or any miss). */
export const fetchLoopDesk = (room: string) => get<LoopDesk>(`${desk(room)}/loop`)
export const loopNext = (room: string, topic: string) => post<LoopAsk>(`${base()}/blocks/${encodeURIComponent(topic)}/next?room=${encodeURIComponent(room)}`)
export const loopHint = (attempt: string, rung: 1 | 2) => post<{ rung: number; text: string | null }>(`${base()}/attempts/${encodeURIComponent(attempt)}/hint`, { rung })
/** One answer; `shown` is "Show me" (a give-up, recorded as one). `seconds` is time on this question only. */
export const loopAnswer = (attempt: string, response: LoopGiven, seconds: number, shown = false) =>
  post<LoopResult>(`${base()}/attempts/${encodeURIComponent(attempt)}/answer`, { response: shown ? null : response, seconds: Math.max(0, Math.round(seconds * 10) / 10), shown })
export const loopFinish = (room: string, attempts: string[]) => post<{ alone: number; tried: number; solo: { alone: number; tried: number } }>(`${desk(room)}/finish-loop`, { attempts })
/** The index of the right option from the server's answer text ("B. text" or the option itself); -1 when unknown. */
export function rightIndex(answer: string | null | undefined, options: string[]): number {
  if (!answer) return -1
  const m = /^([A-H])\. /.exec(answer)
  if (m) return m[1]!.charCodeAt(0) - 65
  return options.findIndex((o) => o.trim() === answer.trim())
}
/** What the desk says about the kind of question the loop picked. */
export const LOOP_MODE_LINE: Record<LoopMode, string> = {
  practice: 'Practice · hints are free',
  confirm: 'One check question to confirm this topic · no hints',
  review: 'A review: this topic is due to come back',
  review_confirm: 'One check question to keep this topic · no hints'
}
export const deskHint = (item_id: string, rung: 1 | 2) => post<{ rung: number; text: string }>(`/api/items/${encodeURIComponent(item_id)}/hint`, { rung, student_id: sid() })

/** A desk question as the practice room plays it: the key stays on the server (right -1) until a check comes back. */
export const deskQuestions = (qs: DeskQ[] | undefined) =>
  (qs ?? [])
    .filter((q) => q.text && Array.isArray(q.options) && q.options.length > 0)
    .map((q) => ({ id: q.item_id, skill: q.skill, q: q.stem ? `${q.stem}\n\n${q.text}` : q.text, options: q.options, right: -1, why: '', source: q.source, hints: ['', ''] as [string, string] }))

/** A desk call that failed, said plainly: the server's refusal, or that it isn't answering. Nothing on screen changed. */
export function deskError(e: unknown, what: 'checked' | 'shown' | 'saved'): string {
  if (e instanceof ApiError) {
    const d = detailOf(e.body)
    if (e.status === 403 || e.status === 409) return `Not ${what}. ${d ?? 'This desk isn’t open.'} Go back to Arena and open the desk again.`
    return `Not ${what} (error ${e.status}).${d ? ` ${d}` : ''} Try again.`
  }
  return `Not ${what}: Funda isn’t answering. Your answer is still here. Try again.`
}

/**
 * Review fix 2 (round 3): a past paper answers a submit with 409 once its run is closed ("open this room first"). After a
 * send, that most likely means an earlier send was marked and its reply got lost. So it isn't "can't mark": read the
 * record again and say what it holds.
 */
export const isClosedPaper = (e: unknown, room: string | null | undefined) => !!room && e instanceof ApiError && e.status === 409
export async function paperAfter409(room: string, since: number): Promise<string> {
  try {
    const { played } = await fetchArena()
    // the record is oldest first; a minute of slack for the server's clock against this one
    const run = (played ?? []).filter((r) => r.room === room && r.state !== 'live' && new Date(r.at).getTime() >= since - 60_000).at(-1)
    if (run) return `It was already marked: ${run.headline} It’s in your record in Arena.`
  } catch {
    /* the record didn't load either: say what we know */
  }
  return 'This paper may already be marked: the server has no open paper for you. Go back to Arena to see your record.'
}
