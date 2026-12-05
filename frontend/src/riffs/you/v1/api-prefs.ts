/**
 * You v1: what the student says about themselves, saved on the server (prototype/api/you_prefs.py).
 * Settings (language, tone, how long it thinks, the model, pick-ups), the habit view's reset, and the beliefs the
 * student disputes. These are the student's own words: they never move a level or a proof, only a check does.
 * Each save answers locally first and goes back to what the server says if it refuses; with no backend (or under
 * vitest) everything stays local, exactly as before. Sample ids (the sample beliefs) are never sent.
 */
import { api, get, liveOr, sid } from '@/api/client'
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
/** save one setting; the page already shows it, so a refusal only logs (the next load shows what the server has) */
export async function savePref(key: Pref, value: string) {
  if (!reachable) return
  try { await api(`${U()}/settings`, { method: 'PUT', json: { [key]: value } }) } catch (e) { console.warn('[funda] you settings', e) }
}

const isLive = (id: string) => !!live.beliefs?.some((b) => b.id === id)
export async function disputeK(id: string, yours = 'I know this') {
  dispute(id, yours)
  if (!reachable || !isLive(id)) return
  try { await api(`${U()}/disputes/${encodeURIComponent(id)}`, { method: 'PUT', json: { yours } }) } catch (e) { console.warn('[funda] you dispute', e) }
}
export async function undisputeK(id: string) {
  undispute(id)
  if (!reachable || !isLive(id)) return
  try { await api(`${U()}/disputes/${encodeURIComponent(id)}`, { method: 'DELETE' }) } catch (e) { console.warn('[funda] you undispute', e) }
}
export async function resetHabitsK() {
  resetHabits()
  if (!more.habits.live) return
  try { await api(`/api/students/${encodeURIComponent(sid())}/habits/reset`, { method: 'POST', json: {} }); void loadHabits() } catch (e) { console.warn('[funda] you habits reset', e) }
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
