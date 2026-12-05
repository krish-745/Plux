/**
 * The onboarding backend, as this riff calls it. Every call goes to `/api/onboarding/...`, which next.config.ts
 * rewrites to the API (FUNDA_API; see next.config.ts). The browser never calls a model: the backend does
 * (the pass's lines), through LiteLLM.
 *
 * Contract: `prototype/api/onboarding.py` (steps, the check, finish) and `prototype/api/onboarding_v4.py` (teach,
 * test-out, auto claims, about, describe) on wbs/6.55-onboarding-v4-api.
 */

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

const BASE = '/api/onboarding'

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method,
    headers: body === undefined ? undefined : { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body)
  })
  const text = await r.text()
  const data = text ? JSON.parse(text) : {}
  if (!r.ok) {
    const d = data?.detail
    /* A plan the rules can't make comes back as {detail: {blocked_by, rule_text, nearest}} (engine2 levers_router). */
    const msg = typeof d === 'string' ? d
      : Array.isArray(d) ? d.map((x: { msg: string }) => x.msg).join('; ')
      : d?.rule_text ? [d.rule_text, d.nearest].filter(Boolean).join(' ')
      : `HTTP ${r.status}`
    throw new ApiError(r.status, msg)
  }
  return data as T
}

/* ── shapes ─────────────────────────────────────────── */

export interface ApiGoal { id: string; name: string; plan_mode: string }
export interface ApiOptions {
  programmes: { name: string; covered: boolean }[]
  goals: ApiGoal[]
  mapped_goals: ApiGoal[]
  limits: { check_cap: number }
  past_cores?: { code: string; name: string; semester: number }[]
}
export interface ApiQuestion { item_id: string; format: 'mcq' | 'msq' | 'numeric' | string; text: string; stem: string | null; options: string[] | null }
export interface ApiNext {
  done: boolean
  subject?: { code: string; name: string }
  progress?: { asked: number; cap: number }
  question?: ApiQuestion
}
export interface ApiGraded { correct: boolean; dont_know: boolean; answer: string | null }
export interface ApiSubjectResult { code: string; name: string; asked: number; right: number; level: 'strong' | 'mixed' | 'needs_work' | null }
export interface ApiReveal {
  student_id: string
  name: string
  goal: string
  plan: {
    version: number
    semesters: number
    this_semester: { code: string; name: string }[]
    first_step: { topic: string; minutes: number } | null
    week_minutes: number | null
  }
  later: string[]
}

/* ── calls ──────────────────────────────────────────── */

export const options = (q: { semester?: number; programme?: string } = {}) => {
  const s = new URLSearchParams()
  if (q.semester) s.set('semester', String(q.semester))
  if (q.programme) s.set('programme', q.programme)
  return call<ApiOptions>('GET', `/options${s.size ? `?${s}` : ''}`)
}
export const start = () => call<{ id: string }>('POST', '')
/** The draft as saved; once finished it carries the student id and the reveal. */
export const get = (id: string) => call<{ student_id: string | null; reveal: ApiReveal | null }>('GET', `/${id}`)
export const step = (id: string, name: string, value: unknown) =>
  call<{ saved: string; next_step: string }>('PATCH', `/${id}`, { step: name, value })

export const teachable = (id: string) => call<{ subjects: { code: string; name: string }[] }>('GET', `/${id}/teachable`)
export const teach = (id: string, code: string | null) => call('POST', `/${id}/teach`, { code })
export const testoutNext = (id: string) => call<ApiNext & { summary?: ApiSubjectResult }>('POST', `/${id}/testout/next`)
export const claimsAuto = (id: string) => call<{ levels: Record<string, string> }>('POST', `/${id}/claims/auto`)
export const checkNext = (id: string) => call<ApiNext & { summary?: ApiSubjectResult[] }>('POST', `/${id}/check/next`)
export const checkSkip = (id: string) => call('POST', `/${id}/check/skip`)
export const about = (id: string, text: string) => call('POST', `/${id}/about`, { text })
export const describe = (id: string) => call<{ intro: string; tags: string[]; by: 'model' | 'code' }>('POST', `/${id}/describe`)
export const finish = (id: string) => call<{ student_id: string; reveal: ApiReveal }>('POST', `/${id}/finish`)

/** Grade one answer. `which` is the test-out or the check. `response` is the option's index, or the typed text. */
export const answer = (id: string, which: 'testout' | 'check', body: { item_id: string; response?: number | string | number[]; dont_know: boolean; seconds: number }) =>
  call<ApiGraded>('POST', `/${id}/${which}/answer`, body)
