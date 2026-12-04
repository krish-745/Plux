import { get, post, sid, liveOr } from '@/api/client'
import { DECK, stepFor, type Card, type Step } from './data'

export type TodayResponse = { step?: { topic_name?: string; reason_words?: string; minutes?: number; items?: unknown[] }; alternatives?: unknown[]; changes?: unknown[]; week_minutes?: number; blocks_open?: number; blocks_total?: number; progress?: unknown; coverage?: unknown }
export type Nudge = { id: number; text?: string; status?: string }
/** One open proposal card, as GET /students/{sid}/proposals returns it (prototype/api/proposals.py card()). */
export type Proposal = {
  id: number; kind?: string; payload?: Record<string, unknown>; reason?: string; status?: string; tier?: number
  surprise_words?: string; preview?: { added?: string[]; removed?: string[]; moved?: string[]; week_changes?: number }
}

/** The words the Ask row shows for a LIVE proposal: what changes and why, from the card's own fields. */
export function proposalText(p: Proposal): { what: string; why: string } {
  const pv = p.preview ?? {}
  const pay = p.payload ?? {}
  const list = (xs?: string[]) => (xs ?? []).slice(0, 3).join(', ')
  const what =
    pv.added?.length ? `Add ${list(pv.added)}`
    : pv.removed?.length ? `Drop ${list(pv.removed)}`
    : pv.moved?.length ? `Move ${list(pv.moved)}`
    : p.kind === 'set_hours' && pay.hours_per_week != null ? `Plan ${String(pay.hours_per_week)} hours a week`
    : p.kind === 'change_goal' && pay.goal_id ? `Change your goal to ${String(pay.goal_id)}`
    : p.kind === 'reject_course' && pay.code ? `Drop ${String(pay.code)}`
    : p.kind === 'choose_option' && pay.choice ? `Take option ${String(pay.choice)}${pay.topic ? ` for ${String(pay.topic)}` : ''}`
    : p.kind === 'revert' ? `Put back an earlier change${pay.version != null ? ` (v${String(pay.version)})` : ''}`
    : (p.kind ?? 'A change to your plan').replace(/_/g, ' ')
  const why = [p.reason, p.surprise_words ? `Note: ${p.surprise_words}.` : ''].filter(Boolean).join(' ')
  return { what, why }
}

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
