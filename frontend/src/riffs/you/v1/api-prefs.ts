/**
 * You v1: what the student says about themselves, saved on the server (prototype/api/you_prefs.py).
 * Settings (language, tone, how long it thinks, the model, pick-ups), the habit view's reset, and the beliefs the
 * student disputes. These are the student's own words: they never move a level or a proof, only a check does.
 * Live, each save waits for the server and changes the screen only after a 2xx; a refusal leaves the screen as it was
 * and shows a line saying so (prefs.error). With no backend (or under vitest) everything stays local, as before. Sample ids (the sample beliefs) are never sent.
 */
import { proxy } from 'valtio'
import { ApiError, api, get, liveOr, sid } from '@/api/client'
import { dispute, record, resetHabits, undispute } from './record'
import { live, you } from './state'
import { loadHabits, loadRewards, more, underTest } from './api-more'
import { EFFORTS, LANGS, TONES } from './data'

const U = () => `/api/students/${encodeURIComponent(sid())}/you`

interface SettingsApi { lang: string | null; tone: string | null; effort: string | null; model: string | null; pick_ups: string | null }
/** set once GET /you/settings answers: only then do saves go to the server (no backend, or vitest: everything stays local) */
let reachable = false
interface DisputesApi { disputes: { topic: string; yours: string; on: string }[] }

const pickIn = <T extends string>(v: string | null, list: readonly T[]): T | null => (v != null && (list as readonly string[]).includes(v) ? (v as T) : null)

/** read the saved settings and disputes onto the page; call after the beliefs are seeded so a dispute has a belief to sit on */
export async function loadPrefs() {
  if (underTest()) return
  const s = await liveOr(() => get<SettingsApi>(`${U()}/settings`), null, 'you: settings')
  if (s.data) {
    reachable = true
    const d = s.data
    record.lang = pickIn(d.lang, LANGS) ?? record.lang
    record.tone = pickIn(d.tone, TONES) ?? record.tone
    record.effort = pickIn(d.effort, EFFORTS.map((e) => e.id)) ?? record.effort
    record.model = d.model ?? record.model
    record.pickUps = pickIn(d.pick_ups, ['On', 'Fewer', 'Off'] as const) ?? record.pickUps
  }
  const x = await liveOr(() => get<DisputesApi>(`${U()}/disputes`), null, 'you: disputes')
  for (const d of x.data?.disputes ?? []) {
    const st = record.beliefs[d.topic]
    if (st) st.disputed = { yours: d.yours, on: new Date(d.on).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) }
  }
}

type Pref = 'lang' | 'tone' | 'effort' | 'model' | 'pick_ups'
const WHAT: Record<Pref, string> = { lang: 'the language', tone: 'the tone', effort: 'how long it thinks', model: 'the model', pick_ups: 'pick-ups' }

/** the last save the server refused, shown only on the section that sent it; cleared by the next save that lands */
export type Where = 'beliefs' | 'settings' | 'keeps'
export const prefs = proxy({ error: null as { at: Where; text: string } | null })
export const errorAt = (at: Where) => (prefs.error?.at === at ? prefs.error.text : null)
/** a save that landed clears its own section's refusal line, not another section's */
export const cleared = (at: Where) => { if (prefs.error?.at === at) prefs.error = null }
export const refused = (what: string, e: unknown, at: Where) => {
  console.warn(`[funda] you: ${what}`, e)
  const why = e instanceof ApiError ? (e.status === 422 ? 'The server didn’t accept that value.' : `The server said ${e.status}.`) : 'The server didn’t answer.'
  prefs.error = { at, text: `Couldn’t save ${what}. ${why} Nothing changed.` }
}
/** test seam: vitest never runs loadPrefs, so a test marks the server reachable itself (with @/api/client mocked) */
export function setReachable(on: boolean) { reachable = on }

/** save one setting. Live: the screen changes only after the server says yes; a refusal leaves it as it was and says
 *  so. No backend (or under vitest): it changes locally at once, as before. */
export async function savePref(key: Pref, value: string, apply: () => void): Promise<boolean> {
  if (!reachable) { apply(); return true }
  try {
    await api(`${U()}/settings`, { method: 'PUT', json: { [key]: value } })
  } catch (e) { refused(WHAT[key], e, key === 'pick_ups' ? 'keeps' : 'settings'); return false }
  apply()
  cleared(key === 'pick_ups' ? 'keeps' : 'settings')
  return true
}

const isLive = (id: string) => !!live.beliefs?.some((b) => b.id === id)
/** a dispute on a live belief is marked only once the server keeps it; a sample belief stays local and is never sent */
export async function disputeK(id: string, yours = 'I know this'): Promise<boolean> {
  if (!reachable || !isLive(id)) { dispute(id, yours); return true }
  try {
    await api(`${U()}/disputes/${encodeURIComponent(id)}`, { method: 'PUT', json: { yours } })
  } catch (e) { refused('your dispute', e, 'beliefs'); return false }
  dispute(id, yours)
  cleared('beliefs')
  return true
}
export async function undisputeK(id: string): Promise<boolean> {
  if (!reachable || !isLive(id)) { undispute(id); return true }
  try {
    await api(`${U()}/disputes/${encodeURIComponent(id)}`, { method: 'DELETE' })
  } catch (e) { refused('dropping the dispute', e, 'beliefs'); return false }
  undispute(id)
  cleared('beliefs')
  return true
}
/** "Start learning over": live, the habit view says Reset only after POST /habits/reset lands, then re-reads */
export async function resetHabitsK(): Promise<boolean> {
  if (!more.habits.live) { resetHabits(); return true }
  try {
    await api(`/api/students/${encodeURIComponent(sid())}/habits/reset`, { method: 'POST', json: {} })
  } catch (e) { refused('the habit reset', e, 'settings'); return false }
  resetHabits()
  cleared('settings')
  if (!underTest()) void loadHabits()
  return true
}

/** the front of the pass: name, course line and goal from GET /api/students, this week's proof-days from rewards.
 *  Tags, the intro and what you can teach come from the onboarding chat, which no route returns yet (sample). */
interface CardApi { id: string; name: string | null; programme: string | null; year: number | null; goal: string | null }
export async function loadPass() {
  if (underTest()) return
  const c = await liveOr(() => get<CardApi[]>('/api/students'), null, 'you: pass')
  const me = c.data?.find((s) => s.id === sid())
  if (me) {
    if (me.name) you.over.name = me.name
    if (me.programme && me.year) you.over.line = `${me.programme} · year ${me.year}`
    if (me.goal) you.over.heading = me.goal
  }
  const r = await loadRewards()
  if (r && r.week.thisWeek != null) you.over.days = { kept: r.week.thisWeek, target: r.week.target ?? 4 }
}
