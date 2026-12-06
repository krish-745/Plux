import { api, get, post, sid } from '@/api/client'
import { GOALS, NOT_SURE, PROGRAMMES, type Goal, type Item, type Programme } from './script'

export interface Draft { id: string; student_id?: string | null; next_step?: string; [key: string]: unknown }

/** The parts of GET /api/onboarding/options this riff reads. */
export interface OptionGoal { id: string; name: string; plan_mode?: string; mapped?: boolean }
export interface PastCore { code: string; name: string; semester?: number }
export interface Options {
  programmes: { name: string; covered: boolean }[]
  goals: OptionGoal[]
  mapped_goals: OptionGoal[]
  past_cores?: PastCore[]
}

const at = (id: string) => `/api/onboarding/${encodeURIComponent(id)}`

export const startDraft = () => post<Draft>('/api/onboarding')
export const options = (q: { semester?: number; programme?: string } = {}) => {
  const qs = new URLSearchParams()
  if (q.semester !== undefined) qs.set('semester', String(q.semester))
  if (q.programme) qs.set('programme', q.programme)
  const s = qs.toString()
  return get<Options>(`/api/onboarding/options${s ? `?${s}` : ''}`)
}
/** The load, or null after `ms`: a slow backend hands the script to the sample path instead of stalling it. */
export const within = <T,>(load: Promise<T>, ms = 4000): Promise<T | null> =>
  Promise.race([load.catch(() => null), new Promise<null>((res) => setTimeout(() => res(null), ms))])

/** The goal picker's list: the six goals onboarding was designed with (script.ts GOALS, product call), keeping only those
 *  the server still offers, with its plan_mode. The audit's all-nine list was reverted (6 Dec). The samples offline. */
export function liveGoals(opts: Options | null): Goal[] {
  if (!opts?.goals?.length) return GOALS
  const kept = GOALS.flatMap((x) => {
    const g = opts.goals.find((o) => o.id === x.id)
    return g ? [{ ...x, planMode: g.plan_mode }] : []
  })
  return kept.length ? kept : GOALS
}

/** The programme picker's list: every live programme, keeping the sample's id and short name where the names match (the
 *  rest use their own name as id). The samples only when options didn't load. */
export function livePrograms(opts: Options | null): Programme[] {
  if (!opts?.programmes?.length) return PROGRAMMES
  return opts.programmes.map((p) => {
    const known = PROGRAMMES.find((x) => norm(x.name) === norm(p.name))
    const short = p.name.replace(/^(B\.Tech|BS|B\.S\.) in /, '').replace(/ Engineering$/, '')
    return { id: known?.id ?? p.name, name: p.name, short: known?.short ?? short, covered: p.covered }
  })
}

/** The programme's earlier cores, with the codes `not_passed` needs. */
export const pastCoresLive = (semester: number, programme: string) => options({ semester, programme }).then((o) => o.past_cores ?? [])
export const draft = (id: string) => get<Draft>(at(id))
export const saveStep = (id: string, step: string, value: Record<string, unknown>) =>
  api<{ saved: string; next_step: string }>(at(id), { method: 'PATCH', json: { step, value } })
export const nextCheck = (id: string) => post<Record<string, unknown>>(`${at(id)}/check/next`)
/** The test-out (prototype/api/onboarding_v4.py): subjects with enough trusted questions, the strength, then its items. */
export interface Teachable { code: string; name: string; semester?: number | null; questions?: number }
export const teachableLive = (id: string) => get<{ subjects: Teachable[] }>(`${at(id)}/teachable`).then((r) => r.subjects ?? [])
/** `replayOf`: a walk-through student's replay (autopilot), so the test-out asks that student the same questions each time. */
export const saveTeach = (id: string, code: string | null, replayOf?: string) =>
  post<{ saved: string; code: string | null }>(`${at(id)}/teach`, replayOf ? { code, replay_of: replayOf } : { code })
export const nextTestout = (id: string) => post<Record<string, unknown>>(`${at(id)}/testout/next`)
export const answerTestout = (id: string, body: CheckAnswerBody) => post<Record<string, unknown>>(`${at(id)}/testout/answer`, body)
/** A replay's finished test-out onto the replayed student's own record (check evidence; re-plans; once per course). */
export const applyTestout = (id: string) => post<{ right: number; asked: number; version: number; already?: boolean }>(`${at(id)}/testout/apply`)
export interface CheckAnswerBody { item_id: string; response: number | number[] | string | null; dont_know: boolean; seconds: number }
export const answerCheck = (id: string, body: CheckAnswerBody) => post<Record<string, unknown>>(`${at(id)}/check/answer`, body)
export const skipCheck = (id: string) => post<Record<string, unknown>>(`${at(id)}/check/skip`)
export const askGuide = (id: string, text: string, step?: string) => post<Record<string, unknown>>(`${at(id)}/ask`, { text, step })
export const guide = (id: string, step: string, text: string) => post<Record<string, unknown>>(`${at(id)}/guide`, { step, text })
export const finish = (id: string) => post<{ student_id: string; reveal?: unknown }>(`${at(id)}/finish`)

/* ── adapters: the riff's answers → the bodies the draft route validates (prototype/api/onboarding.py `_value`) ── */

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()

/** A goal id the backend knows: the same id if it's in the list, else the goal whose name matches, else null. */
export function resolveGoal(id: string, goals: OptionGoal[] | null | undefined): string | null {
  if (!goals) return id // options didn't load: the sample ids are the backend's ids
  if (goals.some((g) => g.id === id)) return id
  const n = norm(id)
  return goals.find((g) => norm(g.name) === n || norm(g.id) === n)?.id ?? null
}

/** PATCH step `goals`. An id the backend doesn't know becomes "not sure" (which then asks sharpen). */
export function goalsValue(lead: string, others: string[], opts: Options | null) {
  const l = lead === NOT_SURE ? NOT_SURE : resolveGoal(lead, opts?.goals) ?? NOT_SURE
  const o = others.map((g) => resolveGoal(g, opts?.goals)).filter((g): g is string => !!g && g !== l)
  return { lead: l, others: o.slice(0, 2) }
}

/** PATCH step `sharpen`: one of the goals Funda can plan (`mapped_goals`), or null when it isn't one. */
export function sharpenValue(choice: string, opts: Options | null) {
  const c = resolveGoal(choice, opts?.mapped_goals)
  return c ? { choice: c } : null
}

/** PATCH step `background`. `notPassed` holds core CODES from the live past_cores; anything else is dropped. */
export function backgroundValue(programmeName: string, semester: number, notPassed: string[], cores: PastCore[] | null, opts: Options | null, cgpa?: number | null) {
  const programme = opts?.programmes.find((p) => norm(p.name) === norm(programmeName))?.name ?? programmeName
  const codes = new Set((cores ?? []).map((c) => c.code))
  const base = { programme, semester, not_passed: notPassed.filter((c) => codes.has(c)) }
  // a typed CGPA the student gave (the route takes 0 to 10); never sent when unknown
  return typeof cgpa === 'number' && cgpa >= 0 && cgpa <= 10 ? { ...base, cgpa } : base
}

/** The live teachable subject a sample topic name stands for (normalised name match), or null. */
export function teachCode(topic: string, subjects: Teachable[] | null | undefined): string | null {
  const n = norm(topic)
  const hit = subjects?.find((s) => norm(s.name) === n) ?? subjects?.find((s) => norm(s.name).includes(n) || n.includes(norm(s.name)))
  return hit?.code ?? null
}

/** What a multi-select pick is carried as through Diagnostic's one string: the chosen option texts, as JSON. */
export const packPicks = (picked: string[]) => JSON.stringify(picked)

/** POST check/answer (or testout/answer). Per format (prototype/api/grading.py): MCQ is graded on the option INDEX,
 *  msq on the list of indexes, numeric on the typed text. Never the option text. */
export function checkAnswerBody(item: Item, pick: string, dontKnow: boolean, rawSeconds = 0): CheckAnswerBody {
  const seconds = Math.min(3600, Math.max(0, rawSeconds)) // the route takes 0 to 3600
  if (dontKnow) return { item_id: item.skill, response: null, dont_know: true, seconds }
  if (item.format === 'numeric') {
    const typed = pick.trim()
    if (!typed) throw new Error('type an answer, or press Don’t know')
    return { item_id: item.skill, response: typed.slice(0, 100), dont_know: false, seconds }
  }
  if (item.format === 'msq') {
    let texts: unknown
    try { texts = JSON.parse(pick) } catch { texts = null }
    if (!Array.isArray(texts) || !texts.length) throw new Error('pick at least one option')
    const idx = texts.map((t) => item.options.indexOf(String(t)))
    if (idx.some((i) => i < 0)) throw new Error(`pick is not one of the question's options: ${pick}`)
    return { item_id: item.skill, response: [...new Set(idx)].sort((x, y) => x - y), dont_know: false, seconds }
  }
  const index = item.options.indexOf(pick)
  if (index < 0) throw new Error(`pick is not one of the question's options: ${pick}`)
  return { item_id: item.skill, response: index, dont_know: false, seconds }
}

/** Adapt the backend's public question to the riff's diagnostic item. mcq and msq need plain string options (option i
 *  on screen is option i on the server); numeric needs none. Anything else (no format, or no gradable shape) is null,
 *  and that one question falls back to a sample. */
export function toCheckItem(raw: Record<string, unknown>, subject?: string): Item | null {
  const format = raw.format
  if (format !== 'mcq' && format !== 'msq' && format !== 'numeric') return null
  let options: string[] = []
  if (format !== 'numeric') {
    if (!Array.isArray(raw.options) || raw.options.length === 0) return null
    if (!raw.options.every((o) => typeof o === 'string' && o.trim())) return null
    options = raw.options as string[]
  }
  const ask = String(raw.text ?? raw.stem ?? '')
  const itemId = String(raw.item_id ?? '')
  if (!itemId || !ask) return null
  return { skill: itemId, subject: subject ?? 'Onboarding check', source: 'Backend onboarding check', ask, options, right: '', format }
}

/** Finish the draft. If the check is the only thing left (not started, cut short, or reset by an edit-back), skip it
 *  first; any other missing step is logged and left to the 409. */
export async function finishLive(id: string) {
  const d = await draft(id)
  if (d.student_id) return { student_id: d.student_id }
  if (d.next_step === 'check') await skipCheck(id)
  else if (d.next_step !== 'finish') console.warn(`[funda] onboarding finish: still to answer ${d.next_step}`)
  return finish(id)
}

/** Persist the returned student id for the rest of the app. */
export function rememberStudent(result: { student_id?: string | null }) {
  if (result.student_id && typeof window !== 'undefined') {
    try { localStorage.setItem('funda.sid', result.student_id) } catch { /* storage blocked: the id lives for this page only */ }
  }
  return result.student_id ?? sid()
}
