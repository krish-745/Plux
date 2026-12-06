/**
 * Arena v1 on the real backend. Every score here is made by code on the server (prototype/api/arena.py, main.py's
 * /mock routes): the browser sends what the student did and shows what comes back. There is no sample fallback for a
 * room: when the server can't be reached the room says so and offers a retry, so nothing is marked against a guess.
 *
 *   GET  /api/students/{sid}/arena                         the record, a level per scored axis, the sprint ghost
 *   GET  /api/students/{sid}/mock, POST .../mock/answers   the OA mock (main.py)
 *   GET  /api/students/{sid}/arena/paper/{room}, POST .../submit   a timed past paper
 *   GET  /api/students/{sid}/arena/practice/{room}, POST .../check, .../finish   the practice desk
 *   POST /api/items/{id}/hint                              hint rungs 1 and 2 (stored hints)
 *   POST /api/students/{sid}/arena/talk/{room}/score       a talk room's rubric
 *   POST /api/students/{sid}/arena/sprint, .../answer, .../finish
 *   POST /api/students/{sid}/arena/market, .../quote, .../finish   the market-making room
 */
import { get, post, sid } from '@/api/client'
import type { MockQ } from '@/mvp/arena'
import type { Axis, Opponent, PlayedMatch, PlayedState } from '@/base/arena'
import { LEVELS, ROOMS, STUDIO, WHY, type GoalId } from './data'

const base = () => `/api/students/${encodeURIComponent(sid())}/arena`

/* ── shapes (prototype/api/arena.py) ───────────────────────────────── */
export interface ApiLevel { level: number; why: string; room: string; at: string }
export interface ApiRun { id: string; room: string; title: string; state: 'counted' | 'practice' | 'live'; headline: string; at: string }
export interface ApiGhost { score: number; ticks: Tick[]; at: string }
export type Tick = 'right' | 'wrong' | 'skip' | 'blank'
export interface ApiHome {
  goal: GoalId | null
  goal_id: string | null
  levels: Record<string, ApiLevel>
  played: ApiRun[]
  ghost: ApiGhost | null
  upcoming: { course_id: string | null; name: string | null; date: string; days: number } | null
  solo: { alone: number; tried: number }
  /** what the plan desk draws from: the first topic names and how many open topics the plan has (6 Dec) */
  plan?: { topics: string[]; n: number }
}
export interface ApiQuestion { item_id: string; text: string; stem: string | null; options: string[]; skill: string; source: string }
export interface ApiCheck { item_id: string; correct: boolean | null; shown: boolean; answer: string | null; answer_index: number; solution: string | null }

export const loadHome = () => get<ApiHome>(base())

/* ── the tape: your level per axis comes from graded runs; an axis nobody scored is 0, "Not graded yet" ── */
export function axesLive(goal: GoalId, o: Opponent, levels: Record<string, ApiLevel>): Axis[] {
  return Object.keys(LEVELS[goal]).map((k) => ({ k, you: levels[k]?.level ?? 0, push: o.push[k] ?? 0, why: levels[k]?.why ?? WHY[k] ?? 'Not graded yet' }))
}

/** "Today", "Yesterday", "3 days ago", "2 weeks ago" from the run's own time */
export function whenWord(iso: string, now = Date.now()): string {
  const days = Math.floor((now - new Date(iso).getTime()) / 86_400_000)
  if (days <= 0) return 'Today'
  if (days === 1) return 'Yesterday'
  if (days < 14) return `${days} days ago`
  if (days < 60) return `${Math.floor(days / 7)} weeks ago`
  return `${Math.floor(days / 30)} months ago`
}

/** The record as the kit's cells: each run is the card it was played against, its title as the run named it. */
export function playedOf(runs: ApiRun[]): PlayedMatch[] {
  return runs.filter((r) => r.state !== 'live').map((r) => {
    const studio = STUDIO.find((s) => s.id === r.room)
    const o = ROOMS[r.room]
    const face = o ? { art: o.art, tint: o.tint, title: r.title } : studio ? { art: studio.art, tint: studio.tint, title: r.title } : { art: 'exam', tint: 'paper' as const, title: r.title }
    return { id: r.id, o: face, when: whenWord(r.at), state: r.state as PlayedState, headline: r.headline }
  })
}

/* ── the OA mock and past papers ───────────────────────────────────── */
export type { MockQ }
export interface PaperEnvelope { minutes: number; questions: ApiQuestion[]; ready: boolean; why: string | null }
export const loadPaper = (room: string) => get<PaperEnvelope & { room: string; title: string }>(`${base()}/paper/${encodeURIComponent(room)}`)
export const submitPaper = (room: string, answers: { item_id: string; response: number | null }[], seconds: number) =>
  post<{ right: number; of: number; results: { item_id: string; correct: boolean | null; answer: string | null; answer_index: number; solution: string | null }[] }>(
    `${base()}/paper/${encodeURIComponent(room)}/submit`, { answers, seconds })

export const paperQuestions = (qs: ApiQuestion[]): MockQ[] =>
  qs.map((q) => ({ id: q.item_id, skill: q.skill, q: q.stem ? `${q.stem}\n\n${q.text}` : q.text, options: q.options, right: -1, why: '', source: q.source }))

/* ── the practice desk ─────────────────────────────────────────────── */
export const loadDesk = (room: string) => get<{ room: string; title: string; questions: ApiQuestion[] }>(`${base()}/practice/${encodeURIComponent(room)}`)
export const checkAnswer = (room: string, item_id: string, response: number | null, shown = false) =>
  post<ApiCheck>(`${base()}/practice/${encodeURIComponent(room)}/check`, { item_id, response, shown })
export const hintText = (item_id: string, rung: 1 | 2) =>
  post<{ rung: number; text: string }>(`/api/items/${encodeURIComponent(item_id)}/hint`, { rung, student_id: sid() })
export interface DeskTry { item_id: string; response: number | null; shown: boolean; hints: number }
export const finishDesk = (room: string, tries: DeskTry[]) =>
  post<{ alone: number; tried: number; solo: { alone: number; tried: number } }>(`${base()}/practice/${encodeURIComponent(room)}/finish`, { tries })

/* ── a talk room ───────────────────────────────────────────────────── */
export interface ApiCriterion { k: string; level: number; quote: string; why: string; better?: string; fix?: boolean }
export const scoreTalk = (room: string, turns: { who: 'you' | 'them'; text: string }[]) =>
  post<{ headline: string; solid: number; criteria: ApiCriterion[]; turns: number }>(`${base()}/talk/${encodeURIComponent(room)}/score`, { turns })

/* ── the sprint ────────────────────────────────────────────────────── */
export interface SprintRun { run_id: string; seconds: number; n: number; items: { q: string; options: number[] }[]; ghost: ApiGhost | null }
export const startSprint = () => post<SprintRun>(`${base()}/sprint`)
export const answerSprint = (run: string, i: number, choice: number | null) => post<{ t: 'right' | 'wrong' | 'skip' }>(`${base()}/sprint/${run}/answer`, { i, choice })
export interface SprintDone { score: number; right: number; wrong: number; reached: number; ticks: Tick[]; accuracy: number; headline: string; ghost: ApiGhost | null; past_ghost: number | null }
export const finishSprint = (run: string) => post<SprintDone>(`${base()}/sprint/${run}/finish`)

/* ── market-making: prices are integer half-points (21 = 10.5); the hidden value stays on the server until finish ── */
export interface MarketFill { side: 'buy' | 'sell'; price: number; size: number }
export interface MarketRound { bid: number; ask: number; size: number; fills: MarketFill[] }
export interface MarketState {
  turn: number; turns: number; done: boolean; dice_shown: number[]; new_die: number | null; prior: number; unit: string
  inventory: number; inventory_limit: number; cash: number; rounds: MarketRound[]
}
export interface MarketRun extends MarketState { run_id: string }
export interface MarketMetrics { pnl: number; average_spread: number; mean_abs_inventory: number; max_abs_inventory: number; spread_discipline: number; update_speed: number | null; adverse_selection: number }
export interface MarketDone { run_id: string; headline: string; pnl: number; metrics: MarketMetrics; dice: number[]; sum: number; fair: number; fair_value: number; rounds: MarketRound[] }
export const startMarket = () => post<MarketRun>(`${base()}/market`)
export const quoteMarket = (run: string, bid: number, ask: number) => post<MarketState & { fills: MarketFill[] }>(`${base()}/market/${run}/quote`, { bid, ask })
export const finishMarket = (run: string) => post<MarketDone>(`${base()}/market/${run}/finish`)

/** a failed call, in words for the room's error line */
export const said = (e: unknown) => (e instanceof Error && 'body' in e && typeof (e as { body: string }).body === 'string' && (e as { body: string }).body.includes('detail')
  ? (() => { try { return String(JSON.parse((e as { body: string }).body).detail) } catch { return 'The server could not do that.' } })()
  : 'The server could not be reached.')

/* ── the Studio rooms: what was handed in is checked again by code on the server ── */
export interface ApiStudioCheck { id: string; label: string; pass: boolean; note: string; tried: boolean; where?: 'count' | number; at?: string }
export const handIn = (ws: 'sheet' | 'canvas' | 'pad' | 'talk', body: { goal: GoalId; text?: string; answers?: string[]; cells?: Record<string, string>; spec?: Record<string, string | number | boolean> }) =>
  post<{ checks: ApiStudioCheck[]; passed: number; status: string }>(`${base()}/studio/${ws}/handin`, body)
