import { ApiError, get, post, sid, liveOr } from '@/api/client'
import { DECK, stepFor, type Card, type Step } from './data'

/** One planned block as /today's `step` carries it (prototype/api/views.py _block_view). */
export type LiveBlock = { topic?: string; topic_name?: string; reason?: string; reason_words?: string; why?: string; minutes?: number; items?: unknown[] }
export type TodayResponse = {
  step?: LiveBlock | null; alternatives?: LiveBlock[]; changes?: unknown[]; week_minutes?: number; blocks_open?: number; blocks_total?: number
  exam_week?: boolean; holiday_off?: boolean; calendar?: { non_teaching_reason?: string | null; holiday?: unknown } | null
  progress?: unknown; coverage?: unknown
}
export type Nudge = { id: number; moment?: string; text?: string; status?: string }
/** One open proposal card, as GET /students/{sid}/proposals returns it (prototype/api/proposals.py card()). */
export type Proposal = {
  id: number; kind?: string; payload?: Record<string, unknown>; reason?: string; status?: string; tier?: number
  surprise_words?: string; preview?: { added?: string[]; removed?: string[]; moved?: string[]; week_changes?: number }
}
/** GET /api/rewards: only the week's proof-days are read here (prototype/api/rewards.py compute()). */
export type Rewards = { streak?: { this_week?: { proof_days?: number; target?: number } } }
/** goal id -> goal name, from GET /api/onboarding/options `goals`. */
export type GoalNames = Record<string, string>

export const DECLINE_REASONS = [
  { id: 'not_enough_time', word: 'Not enough time' },
  { id: 'not_my_goal', word: 'Not my goal right now' },
  { id: 'rather_choose', word: 'I’d rather choose' },
  { id: 'something_else', word: 'Something else' },
] as const
export type DeclineReason = (typeof DECLINE_REASONS)[number]['id']

/** The words the Ask row shows for a LIVE proposal: what changes and why, from the card's own fields. */
export function proposalText(p: Proposal, goals: GoalNames = {}): { what: string; why: string } {
  const pv = p.preview ?? {}
  const pay = p.payload ?? {}
  const list = (xs?: string[]) => (xs ?? []).slice(0, 3).join(', ')
  const what =
    pv.added?.length ? `Add ${list(pv.added)}`
    : pv.removed?.length ? `Drop ${list(pv.removed)}`
    : pv.moved?.length ? `Move ${list(pv.moved)}`
    : p.kind === 'set_hours' && pay.hours_per_week != null ? `Plan ${String(pay.hours_per_week)} hours a week`
    : p.kind === 'change_goal' && pay.goal_id ? `Change your goal to ${goals[String(pay.goal_id)] ?? String(pay.goal_id)}`
    : p.kind === 'reject_course' && pay.code ? `Drop ${String(pay.code)}`
    : p.kind === 'choose_option' && pay.choice ? `Take option ${String(pay.choice)}${pay.topic ? ` for ${String(pay.topic)}` : ''}`
    : p.kind === 'revert' ? `Put back an earlier change${pay.version != null ? ` (v${String(pay.version)})` : ''}`
    : (p.kind ?? 'A change to your plan').replace(/_/g, ' ')
  const why = [p.reason, p.surprise_words ? `Note: ${p.surprise_words}.` : ''].filter(Boolean).join(' ')
  return { what, why }
}

/** The id of the step /today shows when the plan has nothing for today (exam window, holiday). Play hides Start for it. */
export const NO_STEP = 'live-none'

/**
 * The step from /today. `undefined`: /today didn't answer (or sent no step field), so the screen keeps its sample.
 * A live `step: null` is a real answer, "nothing planned today", and is shown as such, never as the sample step.
 */
export function liveStep(raw: TodayResponse): Step | undefined {
  if (raw.step === undefined) return undefined
  const b = raw.step
  if (!b) {
    const why = raw.holiday_off ? 'Today is a holiday on your calendar, so your plan has nothing new.'
      : raw.exam_week ? 'It’s an exam window, so your plan adds nothing new today.'
      : raw.calendar?.non_teaching_reason ? `${raw.calendar.non_teaching_reason}: your plan has nothing for today.`
      : 'Your plan has no open block for today.'
    return { id: NO_STEP, title: 'No step today', why, rule: 'From your plan', min: 0 }
  }
  return {
    id: `live-${b.topic ?? b.topic_name ?? 'step'}`,
    title: b.topic_name ?? b.topic ?? 'Your next block',
    why: b.why ?? b.reason_words ?? '',
    rule: b.reason_words ?? 'From your plan',
    min: b.minutes ?? 0,
  }
}

export function adaptToday(raw: TodayResponse, sample: { step: Step; cards: Card[] }) {
  // GAP: deck cards stay sample. The only deck-like route, GET /challenges/daily, answers 403 "disabled"
  // (daily_challenge is off on this stack), and its cards are bank items (int options), not the Daily Deck's kinds.
  return { step: liveStep(raw), sample: sample.step, cards: sample.cards, summary: raw }
}

export type LiveToday = Awaited<ReturnType<typeof loadToday>>

export async function loadToday(sample: { step: Step; cards: Card[] } = { step: stepFor(10), cards: DECK }, minutes = 30) {
  const student = sid()
  const [today, nudges, proposals, options, goals, rewards] = await Promise.all([
    liveOr(() => get<TodayResponse>(`/api/students/${student}/today?minutes=${minutes}`), {}, 'today'),
    liveOr(() => get<Nudge[]>(`/api/students/${student}/nudges`), [], 'nudges'),
    liveOr(() => get<Proposal[]>(`/api/students/${student}/proposals`), [], 'proposals'),
    liveOr(() => get<Record<string, unknown>>(`/api/students/${student}/options`), {}, 'options'),
    liveOr(() => get<{ goals?: { id: string; name: string }[] }>('/api/onboarding/options'), {}, 'goal names'),
    liveOr(() => get<Rewards>(`/api/students/${student}/rewards`), {}, 'rewards'),
  ])
  return {
    today: today.data, data: adaptToday(today.data, sample), nudges: nudges.data, proposals: proposals.data, options: options.data,
    goals: goalNames(goals.data), rewards: rewards.live ? rewards.data : null,
    /** proposals answered: an empty list then means "nothing to ask", not "show the sample". */
    proposalsLive: proposals.live, nudgesLive: nudges.live,
    live: today.live || nudges.live || proposals.live || options.live,
  }
}

export const goalNames = (o: { goals?: { id: string; name: string }[] }): GoalNames =>
  Object.fromEntries((o.goals ?? []).map((g) => [g.id, g.name]))

/** /today again for other minutes (the 5 / 10 / 30 picker). Undefined when it didn't answer. */
export async function fetchStep(minutes: number): Promise<Step | undefined> {
  try { return liveStep(await get<TodayResponse>(`/api/students/${sid()}/today?minutes=${Math.max(5, minutes)}`)) } catch { return undefined }
}

/** The outcome of a write, for the screen: ok, or the words to show. */
export type WriteResult<T = unknown> = { ok: true; data: T } | { ok: false; error: string }

/** The refusal's own words: FastAPI's `detail` when there is one, else the status. */
export function errorWords(e: unknown): string {
  if (e instanceof ApiError) {
    try {
      const d = (JSON.parse(e.body) as { detail?: unknown }).detail
      if (typeof d === 'string') return d
      if (Array.isArray(d) && d[0] && typeof d[0] === 'object' && 'msg' in d[0]) return String((d[0] as { msg: unknown }).msg)
      if (d && typeof d === 'object' && 'reason' in d) return String((d as { reason: unknown }).reason)
    } catch { /* not JSON */ }
    return `The server said ${e.status}.`
  }
  return 'Couldn’t reach Funda. Nothing was saved.'
}

type ProposalOut = { status?: string; id?: number; blocked_by?: string | null }

/**
 * Approve (C24): only `applied` counts. A stale card comes back as a fresh `proposed` one (the plan moved), and
 * `invalid` / `refused` carry `blocked_by`; none of those flip the card.
 */
export async function approveProposal(id: number): Promise<WriteResult<ProposalOut> & { fresh?: boolean }> {
  try {
    const out = await post<ProposalOut>(`/api/students/${sid()}/proposals/${id}/approve`)
    if (out.status === 'applied') return { ok: true, data: out }
    if (out.status === 'proposed') return { ok: false, fresh: true, error: 'Your plan moved since this was asked. Here it is again, checked against today’s plan.' }
    if (out.status === 'invalid' || out.status === 'refused') return { ok: false, error: out.blocked_by || 'This change can’t be made to your plan.' }
    return { ok: false, error: `This was already ${out.status ?? 'decided'}.` }
  } catch (e) {
    return { ok: false, error: errorWords(e) }
  }
}

/** Decline with the student's reason (C25): only `declined` counts. */
export async function declineProposal(id: number, reason: DeclineReason): Promise<WriteResult<ProposalOut>> {
  try {
    const out = await post<ProposalOut>(`/api/students/${sid()}/proposals/${id}/decline`, { reason })
    return out.status === 'declined' ? { ok: true, data: out } : { ok: false, error: `This was already ${out.status ?? 'decided'}.` }
  } catch (e) {
    return { ok: false, error: errorWords(e) }
  }
}

/** Open or dismiss a nudge (C23). */
export async function markNudge(id: number, status: 'opened' | 'dismissed'): Promise<WriteResult> {
  try {
    const out = await post<{ ok?: boolean }>(`/api/students/${sid()}/nudges/${id}/${status}`)
    return out.ok ? { ok: true, data: out } : { ok: false, error: 'Not saved.' }
  } catch (e) {
    return { ok: false, error: errorWords(e) }
  }
}

/** Picks option A or B for a topic (POST /options/choose). Not for exam dates.
 *  GAP (C22/C26): /options is fetched but has no place on Today yet; it's {} for every student on this stack. */
export const chooseOption = (choice: 'A' | 'B', topic: string) => post(`/api/students/${sid()}/options/choose`, { choice, topic })
