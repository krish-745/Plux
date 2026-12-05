import { api, get, post, sid } from '@/api/client'
import { NOT_SURE, type Item } from './script'

export interface Draft { id: string; student_id?: string | null; next_step?: string; [key: string]: unknown }

/** The parts of GET /api/onboarding/options this riff reads. */
export interface OptionGoal { id: string; name: string; plan_mode?: string }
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

/** The programme's earlier cores, with the codes `not_passed` needs. */
export const pastCoresLive = (semester: number, programme: string) => options({ semester, programme }).then((o) => o.past_cores ?? [])
export const draft = (id: string) => get<Draft>(at(id))
export const saveStep = (id: string, step: string, value: Record<string, unknown>) =>
  api<{ saved: string; next_step: string }>(at(id), { method: 'PATCH', json: { step, value } })
export const nextCheck = (id: string) => post<Record<string, unknown>>(`${at(id)}/check/next`)
export interface CheckAnswerBody { item_id: string; response: number | null; dont_know: boolean; seconds: number }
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
export function backgroundValue(programmeName: string, semester: number, notPassed: string[], cores: PastCore[] | null, opts: Options | null) {
  const programme = opts?.programmes.find((p) => norm(p.name) === norm(programmeName))?.name ?? programmeName
  const codes = new Set((cores ?? []).map((c) => c.code))
  return { programme, semester, not_passed: notPassed.filter((c) => codes.has(c)) }
}

/** POST check/answer. MCQ is graded on the option INDEX (prototype/api/grading.py), never the text. */
export function checkAnswerBody(item: Item, pick: string, dontKnow: boolean, rawSeconds = 0): CheckAnswerBody {
  const seconds = Math.min(3600, Math.max(0, rawSeconds)) // the route takes 0 to 3600
  if (dontKnow) return { item_id: item.skill, response: null, dont_know: true, seconds }
  const index = item.options.indexOf(pick)
  if (index < 0) throw new Error(`pick is not one of the question's options: ${pick}`)
  return { item_id: item.skill, response: index, dont_know: false, seconds }
}

/** Adapt the backend's public question to the riff's diagnostic item. Only MCQ with plain string options renders here
 *  (Diagnostic is multiple choice), so option i on screen is option i on the server. GAP: numeric and msq items
 *  (all the live bank serves today) need an input the riff doesn't have; they return null and the check is skipped. */
export function toCheckItem(raw: Record<string, unknown>, subject?: string): Item | null {
  if (raw.format !== 'mcq' || !Array.isArray(raw.options) || raw.options.length === 0) return null
  if (!raw.options.every((o) => typeof o === 'string' && o.trim())) return null
  const ask = String(raw.text ?? raw.stem ?? '')
  const itemId = String(raw.item_id ?? '')
  if (!itemId || !ask) return null
  return { skill: itemId, subject: subject ?? 'Onboarding check', source: 'Backend onboarding check', ask, options: raw.options as string[], right: '' }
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
