/**
 * What You shows on /mvp, worked out in code from sample data (PRD v2 §3.12, §3.14 YOU-10 to YOU-12, 03f §5):
 * - what Plux thinks you know: each card's proof word, the evidence line MOD-08 gives it, and why (YOU-10);
 * - two small reads, each shown only once there's enough data: Sure and right after 20 judgments (R-033, DLY-06) and
 *   the solo rate (AIR-05, R-127);
 * - what Plux keeps about you, by section, each row with where it came from, Edit, Forget and Keep (KNW-33, KNW-34);
 * - the Quick, Balanced or Deep control with a speed hint, and a model menu only when more than one model is listed
 *   (R-046, MDL-01 to MDL-04).
 * Nothing here calls a model.
 */
import { proxy } from 'valtio/vanilla'
import { activeSkills, type Skill } from '@/base/journey'
import { PROOF4 } from './dock'
import { devData } from './worst'

/* ---------- YOU-10: what Plux thinks you know ---------- */

export interface Belief {
  skill: Skill
  word: (typeof PROOF4)[keyof typeof PROOF4]
  /** MOD-08's evidence line, filled by code. */
  line: string
  /** Why Plux believes it: the count and the age of the evidence ("2 passes, the last one 18 days ago"). */
  why: string
  /** A claim with no test yet (YOU-11): offer 60 seconds to prove it. */
  claim: boolean
}
/** Sample evidence counts, fixed per card so the page reads the same every time. */
function sampleOf(id: string) {
  const h = [...id].reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 997, 7)
  return { passes: 2 + (h % 3), days: 3 + (h % 26), right: 2 + (h % 4), hinted: h % 2 }
}
const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`

export function beliefOf(s: Skill): Belief {
  const x = sampleOf(s.id)
  const word = PROOF4[s.proof]
  if (s.proof === 'claimed') return { skill: s, word, line: 'You said you know it. Not tested yet.', why: 'Your word only, from onboarding', claim: true }
  if (s.proof === 'new') return { skill: s, word, line: 'Not tested yet.', why: 'No checks on it yet', claim: false }
  if (s.proof === 'practising') {
    const total = x.right + 1 + x.hinted
    return { skill: s, word, line: `${x.right} of ${total} right, ${x.hinted} with a hint.`, why: `${plural(total, 'answer')}, the last one ${plural(x.days, 'day')} ago`, claim: false }
  }
  /* Shaky and Proven keep the card's own evidence line, which already says it in MOD-08's words. */
  return { skill: s, word, line: s.ev.replace(/\.?$/, '.'), why: `${plural(x.passes, 'pass', 'passes')}, the last one ${plural(x.days, 'day')} ago`, claim: false }
}
export const beliefs = () => activeSkills().map(beliefOf)

/* ---------- R-033 and R-127: the two reads, only after enough data ---------- */

/** Sure and right shows as an early read after 20 judgments; the engine only weighs it after 50 (DLY-06). */
export const SURE_MIN = 20
export const SOLO_MIN = 5
export interface Reads {
  sure: { right: number; total: number }
  solo: { alone: number; tried: number }
}
/** Sample counts. `?dev&data=empty` shows the first-week page, where neither read has enough data yet. */
export function reads(): Reads {
  if (devData() === 'empty') return { sure: { right: 3, total: 4 }, solo: { alone: 1, tried: 2 } }
  if (devData() === 'one') return { sure: { right: 1, total: SURE_MIN }, solo: { alone: 1, tried: SOLO_MIN } }
  return { sure: { right: 17, total: 22 }, solo: { alone: 14, tried: 19 } }
}
export const sureReady = (r: Reads) => r.sure.total >= SURE_MIN
export const soloReady = (r: Reads) => r.solo.tried >= SOLO_MIN

/* ---------- KNW-33: what Plux keeps about you ---------- */

export const SECTIONS = ['Goals', 'About you', 'How you like to learn', 'Coming up', 'This semester', 'Changed'] as const
export type Section = (typeof SECTIONS)[number]
export interface Kept {
  id: string
  section: Section
  fact: string
  /** Where it came from, in KNW-33's words. */
  from: string
  state: 'kept' | 'proposed'
}
const KEPT: Kept[] = [
  { id: 'k1', section: 'Goals', fact: 'Backend at a product company, by August 2027', from: 'You told me on 3 Nov, in a chat about placements', state: 'kept' },
  { id: 'k2', section: 'About you', fact: '“I want to build the thing, not support it.”', from: 'You told me on 3 Nov, during onboarding', state: 'kept' },
  { id: 'k3', section: 'How you like to learn', fact: 'After class, about 20 minutes at a time', from: 'From 14 sessions', state: 'kept' },
  { id: 'k4', section: 'How you like to learn', fact: 'Likes the walk-through before trying a tree problem', from: 'From 5 Board sessions', state: 'kept' },
  { id: 'k9', section: 'How you like to learn', fact: 'More right before 9 pm: 8 in 10, against 5 in 10 later', from: 'From 40 answers', state: 'kept' },
  { id: 'k5', section: 'Coming up', fact: 'DS mid-sem on 9 Dec', from: 'You told me on 24 Nov, in a chat about exams', state: 'kept' },
  { id: 'k6', section: 'Coming up', fact: 'Sister’s wedding, 18 to 20 Dec', from: 'You said it in the dock on 28 Nov', state: 'proposed' },
  { id: 'k7', section: 'This semester', fact: 'Sem 5: OS, Databases and Algorithms', from: 'From the institute calendar', state: 'kept' },
  { id: 'k8', section: 'Changed', fact: 'Was: data science. Now: backend', from: 'You changed it on 3 Nov', state: 'kept' }
]
export type PickUps = 'On' | 'Fewer' | 'Off'
export const memory = proxy({
  rows: KEPT.map((k) => ({ ...k })),
  pickUps: 'On' as PickUps,
  paused: false,
  /** The last thing forgotten, for the one-line confirmation. */
  forgot: '' as string
})
export function forget(id: string) {
  const r = memory.rows.find((x) => x.id === id)
  memory.rows = memory.rows.filter((x) => x.id !== id)
  memory.forgot = r ? r.fact : ''
}
export function keepRow(id: string) {
  const r = memory.rows.find((x) => x.id === id)
  if (r) r.state = 'kept'
}
export function editRow(id: string, fact: string) {
  const r = memory.rows.find((x) => x.id === id)
  if (r && fact.trim()) Object.assign(r, { fact: fact.trim(), from: 'You edited it today' })
}
export function forgetEverything() {
  memory.rows = []
  memory.forgot = 'everything'
}
export function resetMemory() {
  memory.rows = KEPT.map((k) => ({ ...k }))
  memory.forgot = ''
  memory.paused = false
  memory.pickUps = 'On'
}
export const bySection = (rows: Kept[]) => SECTIONS.map((s) => ({ section: s, rows: rows.filter((r) => r.section === s) })).filter((g) => g.rows.length)

/* ---------- R-046: Quick, Balanced or Deep ---------- */

export type Effort = 'Quick' | 'Balanced' | 'Deep'
/** The speed hints come from our own traces once they exist; these are sample numbers, never a price. */
export const EFFORTS: { id: Effort; hint: string; line: string }[] = [
  { id: 'Quick', hint: 'usually about 2 s', line: 'Short answers, fast' },
  { id: 'Balanced', hint: 'usually about 5 s', line: 'The default' },
  { id: 'Deep', hint: 'usually about 12 s', line: 'Thinks longer on hard ones' }
]
/** The models the backend lists (MDL-01). One model means no menu. `?dev&models=3` shows the menu. */
export function listedModels(search = typeof location === 'undefined' ? '' : location.search): string[] {
  const q = new URLSearchParams(search)
  return q.has('dev') && q.get('models') === '3' ? ['Luna', 'Terra', 'Sol'] : ['Luna']
}
export const settings = proxy({ effort: 'Balanced' as Effort, model: 'Luna' })
