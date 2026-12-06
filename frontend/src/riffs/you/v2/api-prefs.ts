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
import { SET } from '@/base/cards/set'
import { preloadArt } from '@/base/pass/badge'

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
/** `interests`: the cards they're into (claimed at onboarding); `teach`: their strongest proven card, else null (7.21). */
interface PassApi { intro: string; tags: string[]; interests?: { card: string; name: string }[]; teach: { card?: string; name?: string; code?: string; topic: string; proven?: boolean; evidence?: string } | null }
/** The pass's Into and Can teach as the server says them: interests by name (four at most), and the teach card with
 *  its art, or an empty teach (no line) when the server says null. Exported for tests. */
export function servedPass(p: Pick<PassApi, 'interests' | 'teach'>) {
  const t = p.teach
  return {
    tags: (p.interests ?? []).map((x) => x.name).filter(Boolean).slice(0, 4),
    teach: t?.card ? { topic: t.name ?? t.topic, proven: !!t.proven, label: t.proven ? 'Strongest · proven' : 'On your word', art: `/assets/cards/skills/${t.card}.webp` } : { topic: '', proven: false },
    note: t?.card ? (t.proven ? 'proven by a check' : 'on your word') : '',
  }
}
/** GET /pass, where a 404 (no pass written: a seeded student) is null rather than an error. Exported for tests. */
export function passOrNone<T>(load: () => Promise<T>): Promise<T | null> {
  return load().catch((e: unknown) => {
    if (e instanceof ApiError && e.status === 404) return null
    throw e
  })
}
/** The pass's quote is one short voice line, never a bio: the student's own words when they fit (60 characters), else
 *  their switch said plainly from their programme and goal ("Mechanical today, software engineer next."). */
export function shortIntro(words: string | undefined, programme: string | null, goal: string | null): string {
  if (words && words.length <= 60) return words
  const from = (programme ?? '').replace(/^(B\.?Tech|B\.?E|BS|B\.?Sc|BA|M\.?Tech|MS|M\.?Sc|Dual Degree)\.?\s+/i, '').replace(/\s+and\s+Engineering$|\s+Engineering$/i, '').trim()
  const to = (goal ?? '').trim()
  const line = from && to ? `${from} today, ${to.toLowerCase()} next.` : to ? `Heading for ${to.toLowerCase()}.` : ''
  return line && line.length <= 60 ? line : to ? `Heading for ${to.toLowerCase()}.` : words ?? ''
}
type ModelTopic = { topic: string; name: string; state: string; card?: string | null; evidence_source?: string | null; diagnostic_pct?: number | null; claimed_level?: number | null; claim_level?: string | null; for_goal?: boolean }
const cardName = (id: string) => SET.find((k) => k.id === id)?.name
/** The pass's card lines from the student's own model (GET /model): the seal is their strongest proven card (a
 *  diagnostic counts, highest score first), else the card they rated themselves highest on, on their word; "Into" is
 *  the cards they have put a hand up for (claimed or tested), most topics first, then onboarding's tags. A teach line
 *  onboarding saved (/pass) wins over both. */
async function passCards() {
  const m = await liveOr(() => get<{ topics?: ModelTopic[] }>(`/api/students/${encodeURIComponent(sid())}/model`), { topics: [] }, 'you: cards')
  const ts = (m.data.topics ?? []).filter((t) => t.card && cardName(t.card))
  const proven = ts.filter((t) => t.state === 'proven').sort((a, b) => (b.diagnostic_pct ?? 0) - (a.diagnostic_pct ?? 0))
  const claimed = ts.filter((t) => t.state === 'you_said_so').sort((a, b) => (b.claimed_level ?? 0) - (a.claimed_level ?? 0))
  const top = proven[0] ?? claimed[0]
  if (top && !you.over.teach) {
    const art = `/assets/cards/skills/${top.card}.webp`
    await preloadArt(art)
    you.teachNote = proven[0]
      ? [top.evidence_source, top.diagnostic_pct != null ? `${top.diagnostic_pct}%` : ''].filter(Boolean).join(' · ')
      : top.claim_level ? `you said ${top.claim_level}` : 'you said so'
    you.over.teach = { topic: cardName(top.card!)!, proven: !!proven[0], label: proven[0] ? 'Strongest · proven' : 'On your word', art }
  }
  const count = new Map<string, number>()
  for (const t of ts) if (t.state !== 'not_started' || t.evidence_source) count.set(t.card!, (count.get(t.card!) ?? 0) + 1)
  /* topics only: onboarding's tags are how they learn ("learns by doing"), not what they're into */
  /* nothing claimed or tested yet: the cards their goal leans on */
  if (!count.size) for (const t of ts) if (t.for_goal) count.set(t.card!, (count.get(t.card!) ?? 0) + 1)
  const into = [...count].sort((a, b) => b[1] - a[1]).map(([id]) => cardName(id)!)
  you.over.tags = into.slice(0, 4)
}
/** The programme as students say it, short enough that the year chip fits beside it on the pass:
 *  "B.Tech Computer Science and Engineering" → "B.Tech CSE", "B.Tech Mechanical Engineering" → "B.Tech Mechanical". */
const BRANCH: [RegExp, string][] = [
  [/computer science( and engineering)?/i, 'CSE'],
  [/electronics and communication( engineering)?/i, 'ECE'],
  [/electrical( and electronics)?( engineering)?/i, 'EE'],
  [/information technology/i, 'IT'],
  [/chemical engineering/i, 'Chemical'],
  [/civil engineering/i, 'Civil'],
  [/mechanical engineering/i, 'Mechanical'],
  [/aerospace engineering/i, 'Aerospace'],
  [/engineering physics/i, 'Eng. Physics'],
]
export function shortProgramme(p: string): string {
  let out = p.trim()
  for (const [re, to] of BRANCH) out = out.replace(re, to)
  return out.replace(/\s+Engineering$/i, '').replace(/\s+/g, ' ')
}
interface CardApi { id: string; name: string | null; programme: string | null; year: number | null; semester?: number | null; weekly_hours?: number | null; goal: string | null }
export async function loadPass() {
  if (underTest()) return
  const c = await liveOr(() => get<CardApi[]>('/api/students'), null, 'you: pass')
  const me = c.data?.find((s) => s.id === sid())
  if (me) {
    you.live = true
    you.over.name = me.name || me.id // a seeded student has no name: the pass shows their ID
    if (me.programme && me.year) you.over.line = `${shortProgramme(me.programme)} · year ${me.year}`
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
    you.over.intro = shortIntro(you.over.intro, me.programme, me.goal)
  }
  try {
    /* what onboarding wrote for this student's pass (Flow.tsx at finish): the only copy of the intro, tags and teach line */
    const kept = JSON.parse(localStorage.getItem(`funda.pass.${sid()}`) ?? 'null') as { intro?: string; tags?: string[]; teach?: { topic: string; proven: boolean } } | null
    if (kept?.intro) you.over.intro = shortIntro(kept.intro, me?.programme ?? null, me?.goal ?? null)
    if (kept?.tags?.length) you.over.tags = kept.tags.slice(0, 3)
    if (kept?.teach) you.over.teach = kept.teach
  } catch { /* nothing kept, or private mode: the sample lines stay */ }
  /* the server copy (onboarding finish saves it) wins: it works on any device */
  /* a seeded student never went through onboarding, so no pass was written (404): that is an answer, not a failed call.
     The pass then shows what the profile above already gave (goal, programme, year, term, hours). */
  const p = await liveOr(() => passOrNone(() => get<PassApi>(`/api/students/${encodeURIComponent(sid())}/pass`)), null, 'you: pass lines')
  /* the server's own answer for Into and Can teach (7.21): interests are topics, never how they learn (tags), and a
     null teach means there's no Can teach line at all */
  let served = false
  if (p.data) {
    if (p.data.intro) you.over.intro = shortIntro(p.data.intro, me?.programme ?? null, me?.goal ?? null)
    if (Array.isArray(p.data.interests)) {
      served = true
      const v = servedPass(p.data)
      you.over.tags = v.tags
      if (v.teach.art) await preloadArt(v.teach.art)
      you.teachNote = v.note
      you.over.teach = v.teach
    } else if (p.data.teach) you.over.teach = { topic: p.data.teach.topic, proven: false }
  }
  if (you.live && !served) await passCards()
  const r = await loadRewards()
  if (r && r.week.thisWeek != null) you.over.days = { kept: r.week.thisWeek, target: r.week.target ?? 4 }
}
