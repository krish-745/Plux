import { get, post, sid, liveOr } from '@/api/client'
import { DECK, stepFor, type Card, type Step } from './data'

export type TodayResponse = { step?: { topic_name?: string; reason_words?: string; minutes?: number; items?: unknown[] }; alternatives?: unknown[]; changes?: unknown[]; week_minutes?: number; blocks_open?: number; blocks_total?: number; progress?: unknown; coverage?: unknown }
export type Nudge = { id: number; text?: string; status?: string }
export type Proposal = { id: number; payload?: Record<string, unknown>; reason?: string; status?: string }

export function adaptToday(raw: TodayResponse, sample: { step: Step; cards: Card[] }) {
  const step = raw.step
  return {
    step: step ? { ...sample.step, title: step.topic_name ?? sample.step.title, why: step.reason_words ?? sample.step.why, min: step.minutes ?? sample.step.min } : sample.step,
    cards: sample.cards,
    summary: raw,
  }
}

export type LiveToday = Awaited<ReturnType<typeof loadToday>>

export async function loadToday(sample: { step: Step; cards: Card[] } = { step: stepFor(10), cards: DECK }) {
  const student = sid()
  const [today, nudges, proposals, options] = await Promise.all([
    liveOr(() => get<TodayResponse>(`/api/students/${student}/today`), {}, 'today'),
    liveOr(() => get<Nudge[]>(`/api/students/${student}/nudges`), [], 'nudges'),
    liveOr(() => get<Proposal[]>(`/api/students/${student}/proposals`), [], 'proposals'),
    liveOr(() => get<Record<string, unknown>>(`/api/students/${student}/options`), {}, 'options'),
  ])
  return { today: today.data, data: adaptToday(today.data, sample), nudges: nudges.data, proposals: proposals.data, options: options.data, live: today.live || nudges.live || proposals.live || options.live }
}

export const markNudge = (id: number, status: string) => post<{ ok: boolean }>(`/api/students/${sid()}/nudges/${id}/${status}`)
export const approveProposal = (id: number) => post(`/api/students/${sid()}/proposals/${id}/approve`)
export const declineProposal = (id: number, reason = 'something_else') => post(`/api/students/${sid()}/proposals/${id}/decline`, { reason })
/** Picks option A or B for a topic (POST /options/choose). Not for exam dates. */
export const chooseOption = (choice: 'A' | 'B', topic: string) => post(`/api/students/${sid()}/options/choose`, { choice, topic })
