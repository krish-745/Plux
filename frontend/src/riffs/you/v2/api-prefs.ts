/**
 * You v1: what the student says about themselves, saved on the server (prototype/api/you_prefs.py).
 * Settings (language, tone, how long it thinks, the model, pick-ups), the habit view's reset, and the beliefs the
 * student disputes. These are the student's own words: they never move a level or a proof, only a check does.
 * Live, each save waits for the server and changes the screen only after a 2xx; a refusal leaves the screen as it was
 * and shows a line saying so (errors.ts). With no backend (or under vitest) everything stays local, as before. Sample ids (the sample beliefs) are never sent.
 */
import { ApiError, api, get, liveOr, sid } from '@/api/client'
import { cleared, refused } from './errors'
export { errorAt, prefs, refused, cleared, type Where } from './errors'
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
const WHAT: Record<Pref, string> = { lang: 'Couldn’t change the language.', tone: 'Couldn’t change the tone.', effort: 'Couldn’t change how long it thinks.', model: 'Couldn’t change the model.', pick_ups: 'Couldn’t change how often I bring things up.' }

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
  } catch (e) { refused('Couldn’t mark it disputed.', e, 'beliefs'); return false }
  dispute(id, yours)
  cleared('beliefs')
  return true
}
export async function undisputeK(id: string): Promise<boolean> {
  if (!reachable || !isLive(id)) { undispute(id); return true }
  try {
    await api(`${U()}/disputes/${encodeURIComponent(id)}`, { method: 'DELETE' })
  } catch (e) { refused('Couldn’t drop the dispute.', e, 'beliefs'); return false }
  undispute(id)
  cleared('beliefs')
  return true
}
/** "Start learning over": live, the habit view says Reset only after POST /habits/reset lands, then re-reads */
export async function resetHabitsK(): Promise<boolean> {
  if (!more.habits.live) { resetHabits(); return true }
  try {
    await api(`/api/students/${encodeURIComponent(sid())}/habits/reset`, { method: 'POST', json: {} })
  } catch (e) { refused('Couldn’t start your habits over.', e, 'settings'); return false }
  resetHabits()
  cleared('settings')
  if (!underTest()) void loadHabits()
  return true
}

/** the front of the pass: name, course line, goal, semester, hours and the intro from GET /api/students and the student's
 *  'in-their-words' memory, this week's proof-days from rewards. Tags, the intro and what you can teach are what
 *  onboarding's finish saved: GET /api/students/{sid}/pass (the sample stays when a student has none). */
interface PassApi { intro: string; tags: string[]; teach: { code: string; topic: string } | null }
/** GET /pass, where a 404 (no pass written: a seeded student) is null rather than an error. Exported for tests. */
export function passOrNone<T>(load: () => Promise<T>): Promise<T | null> {
  return load().catch((e: unknown) => {
    if (e instanceof ApiError && e.status === 404) return null
    throw e
  })
}
interface CardApi { id: string; name: string | null; programme: string | null; year: number | null; semester?: number | null; weekly_hours?: number | null; goal: string | null }
export async function loadPass() {
  if (underTest()) return
  const c = await liveOr(() => get<CardApi[]>('/api/students'), null, 'you: pass')
  const me = c.data?.find((s) => s.id === sid())
  if (me) {
    you.live = true
    you.over.name = me.name || me.id // a seeded student has no name: the pass shows their ID
    if (me.programme && me.year) you.over.line = `${me.programme} · year ${me.year}`
    if (me.goal) you.over.heading = me.goal
    if (me.semester) {
      you.semester = me.semester
      you.over.term = `Semester ${me.semester} · ${me.semester % 2 ? 'odd' : 'even'} sem`
    }
    if (me.weekly_hours) you.hours = me.weekly_hours
    if (me.weekly_hours) you.over.term = `${you.over.term ? `${you.over.term} · ` : ''}${me.weekly_hours} h a week`
    const m = await liveOr(() => get<{ active: { name: string; description: string }[] }>(`/api/students/${encodeURIComponent(sid())}/memory`), null, 'you: intro')
    const words = m.data?.active.find((k) => k.name === 'in-their-words')
    if (words?.description) you.over.intro = words.description
  }
  try {
    /* what onboarding wrote for this student's pass (Flow.tsx at finish): the only copy of the intro, tags and teach line */
    const kept = JSON.parse(localStorage.getItem(`funda.pass.${sid()}`) ?? 'null') as { intro?: string; tags?: string[]; teach?: { topic: string; proven: boolean } } | null
    if (kept?.intro) you.over.intro = kept.intro
    if (kept?.tags?.length) you.over.tags = kept.tags.slice(0, 3)
    if (kept?.teach) you.over.teach = kept.teach
  } catch { /* nothing kept, or private mode: the sample lines stay */ }
  /* the server copy (onboarding finish saves it) wins: it works on any device */
  /* a seeded student never went through onboarding, so no pass was written (404): that is an answer, not a failed call.
     The pass then shows what the profile above already gave (goal, programme, year, term, hours). */
  const p = await liveOr(() => passOrNone(() => get<PassApi>(`/api/students/${encodeURIComponent(sid())}/pass`)), null, 'you: pass lines')
  if (p.data) {
    if (p.data.intro) you.over.intro = p.data.intro
    if (p.data.tags.length) you.over.tags = p.data.tags
    if (p.data.teach) you.over.teach = { topic: p.data.teach.topic, proven: false }
  }
  const r = await loadRewards()
  if (r && r.week.thisWeek != null) you.over.days = { kept: r.week.thisWeek, target: r.week.target ?? 4 }
}
