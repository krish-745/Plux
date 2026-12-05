/**
 * You v1 on the real backend (integration first draft, wbs/3.14). Loaders and adapters for the parts lane YOU-A owns:
 * beliefs, proof by day and the dot field (GET /api/students/{sid}/model + /api/engine2/{sid}/levels), and what Plux
 * keeps (GET /api/students/{sid}/memory, with confirm, reject, pin, PATCH, DELETE, pause, forget-all, export).
 * Each source has its own liveOr, so one failing route leaves the others live and the sample stays the fallback.
 * Mutations on a sample id (k1, k2...) stay local, exactly as before; only live ids reach the backend.
 */
import { api, get, liveOr, post, sid } from '@/api/client'
import type { Skill } from '@/base/journey'
import { DAYS, FACE, type Belief, type Branch, type KeepGroup, type Kept, type ProofState, type Source, type Sure } from './data'
import { loadPass, loadPrefs } from './api-prefs'
import { cleared, refused } from './errors'
import { decline, download, edit, forget, forgetAll, keep, record, type BeliefState } from './record'
import { live, you, type LiveProof } from './state'

/* ── backend shapes (prototype/api/views.py model(), evidence(); engine2/levels_router.py; memory_store.py) ── */
export interface ApiTopic {
  topic: string
  name: string
  state: ProofState
  for_goal: boolean
  goal_level: number | null
  progress: { checks: number; checks_needed: number; distinct_passes: number; passes_needed: number; last_missed: boolean } | null
  bar: { value: number; faded: boolean; words: string } | null
  claimed_level: number | null
  evidence_source: string | null
  strength: string | null
}
export interface ApiEvidence { event_id: number; topic: string; topic_name: string; item_id: string; score: number; attempts: number; day: number; date?: string; held: boolean }
export interface ApiModel { topics: ApiTopic[]; evidence: ApiEvidence[] }
export interface ApiUnit { topic: string; name: string; label: string; goal_asks: { level: string; line: string } | null; gap: boolean }
export interface ApiLevels { units: ApiUnit[] }
export interface ApiMemory {
  id: number
  would_supersede?: number | null
  type: 'about' | 'learning' | 'goals' | 'pointers'
  name: string
  description: string
  status: string
  origin: string
  pinned: boolean
  created_at: string
  source_label?: string
  replaces?: string | null
}
export interface ApiMemoryList { paused: boolean; active: ApiMemory[]; proposed: ApiMemory[]; older: ApiMemory[] }

const base = () => `/api/students/${encodeURIComponent(sid())}`

/* ── beliefs ── */
/** how many skills stand on the wall: the model sends every touched topic (85 on S028), the wall holds a handful */
export const WALL_MAX = 7

function sureOf(t: ApiTopic): Sure {
  const p = t.progress
  if (t.state === 'proven') return 'sure'
  if (!p || !p.checks) return 'none'
  return p.checks >= p.checks_needed ? 'fairly' : 'unsure'
}
/** the line under the proof word, written by code from the progress counts */
function lineOf(t: ApiTopic): string {
  const p = t.progress
  if (p && p.checks) return `${p.distinct_passes} of ${p.passes_needed} clean passes, ${p.checks} of ${p.checks_needed} checks`
  if (t.state === 'you_said_so') return 'You said you’ve done it'
  return 'Not tested yet'
}
function whyOf(t: ApiTopic, u: ApiUnit | undefined): string {
  const bits = [u ? `${u.label}.` : null, u?.goal_asks?.line ? `${u.goal_asks.line}.` : null,
    t.progress?.last_missed ? 'You missed the last one.' : null, t.bar ? `Strength: ${t.bar.words}.` : null]
  const why = bits.filter(Boolean).join(' ')
  return why || (t.state === 'you_said_so' ? 'You told me in onboarding. No check yet.' : 'Nothing to go on yet.')
}
/** an evidence row as a dated source: the calendar `date` when the route sends it, else the student's `day` (days since start). */
function sourceOf(e: ApiEvidence): Source {
  const quiz = e.item_id.startsWith('quiz')
  const right = e.score >= 50
  return {
    id: `e${e.event_id}`, day: (e.date && shortDate(e.date)) || `Day ${Math.floor(e.day) + 1}`, kind: quiz ? 'quiz' : 'check', span: '',
    what: `${quiz ? 'Quiz' : 'Exercise'}, ${right ? 'right' : 'missed'}${e.attempts > 1 ? `, ${e.attempts} tries` : ''}`,
  }
}
function stateOf(t: ApiTopic): ProofState {
  return t.state === 'proven' && t.bar?.faded ? 'review_due' : t.state
}

export function toBeliefs(m: ApiModel, lv: ApiLevels | null): { list: Belief[]; seeds: Record<string, BeliefState>; names: Record<string, string> } {
  const units = new Map((lv?.units ?? []).map((u) => [u.topic, u]))
  const list: Belief[] = []
  const seeds: Record<string, BeliefState> = {}
  const names: Record<string, string> = {}
  for (const t of m.topics.slice(0, WALL_MAX)) {
    const ev = m.evidence.filter((e) => e.topic === t.topic)
    const b: Belief = {
      id: t.topic, line: lineOf(t), why: whyOf(t, units.get(t.topic)), sure: sureOf(t),
      n: Math.max(t.progress?.checks ?? 0, ev.length), sources: ev.map(sourceOf),
      ...(t.claimed_level != null ? { say: 'I’ve done it' } : {}),
      // the 60-second check is served by topicCheck() below (GET .../topics/{topic}/check); the answers are graded by the server
    }
    list.push(b)
    names[t.topic] = t.name
    seeds[t.topic] = { state: stateOf(t), line: b.line, sure: b.sure, inked: null, provedOn: null, disputed: null }
  }
  return { list, seeds, names }
}

/** a short gradable check for one topic: questions only, the answers come back from gradeTopicCheck */
export interface ApiCheckQ { item_id: string; text: string; stem: string | null; options: string[] | null }
export interface ApiCheckResult { item_id: string; correct: boolean | null; answer: string | null; solution: string | null }
export const topicCheck = (topic: string) =>
  get<{ topic: string; topic_name: string; questions: ApiCheckQ[] }>(`/api/students/${encodeURIComponent(sid())}/topics/${encodeURIComponent(topic)}/check`)
export const gradeTopicCheck = (topic: string, picked: { item_id: string; response: number }[]) =>
  post<{ results: ApiCheckResult[]; right: number; of: number }>(`/api/students/${encodeURIComponent(sid())}/topics/${encodeURIComponent(topic)}/check/answers`, { answers: picked })

/** the wall's card for a live topic: the sample skills are looked up by id, a live topic gets a plain card */
export function skillFor(id: string, state: ProofState, name: string, line: string): Skill {
  return { id, t: name, art: 'book', weight: 'core', proof: FACE[state], ev: line, courses: [] }
}

/* ── proof by day ── */
/**
 * The strip from the model's evidence (its newest 30 answers): a right answer is a proof on its day.
 * Rows now carry a calendar `date`, but the strip still pins the newest answer to the strip's last day
 * (today) and the rest count back from it. GAP: no branch per topic. Backend: a dated evidence route with branch.
 */
export function toProof(ev: ApiEvidence[]): { heat: number[]; proofs: LiveProof[][] } {
  const proofs: LiveProof[][] = Array.from({ length: DAYS }, () => [])
  const right = ev.filter((e) => e.score >= 50 && !e.held)
  const now = Math.max(0, ...ev.map((e) => e.day))
  const branch: Branch = 'Data structures'
  for (const e of right) {
    const i = DAYS - 1 - Math.floor(now - e.day)
    if (i < 0 || i >= DAYS) continue
    proofs[i]!.push({ skill: e.topic_name, what: e.item_id.startsWith('quiz') ? 'Quiz, right' : 'Exercise, right', branch })
  }
  return { heat: proofs.map((p) => Math.min(4, p.length)), proofs }
}

/* ── memory ── */
const GROUP: Record<ApiMemory['type'], KeepGroup> = { about: 'About you', learning: 'How you like to learn', goals: 'Goals', pointers: 'Coming up' }
const shortDate = (iso: string) => {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}
export function toKept(m: ApiMemoryList): { kept: Kept[]; ids: Record<string, number>; pinned: Record<string, boolean>; replacing: Record<string, boolean> } {
  const ids: Record<string, number> = {}
  const pinned: Record<string, boolean> = {}
  const replacing: Record<string, boolean> = {}
  const one = (r: ApiMemory, status: Kept['status']): Kept => {
    const id = `m${r.id}`
    ids[id] = r.id
    pinned[id] = r.pinned
    /* mirrors memory_store.reject: only a would-replace proposal whose name no active row holds is kept as its own */
    if (r.status === 'proposed' && r.would_supersede && !m.active.some((x) => x.name === r.name)) replacing[id] = true
    return {
      id, status, fact: r.description, day: shortDate(r.created_at),
      // older rows (archived, expired, rejected) show under Changed; the backend hides superseded ones
      group: status === 'older' ? 'Changed' : GROUP[r.type] ?? 'About you',
      from: status === 'proposed' && r.replaces ? `${r.source_label ?? 'You said'}. Would replace “${r.replaces}”` : r.source_label ?? r.origin,
      // GAP: memory rows carry no sensitive flag; a personal fact can't be told apart here
    }
  }
  const kept = [...m.proposed.map((r) => one(r, 'proposed')), ...m.active.map((r) => one(r, 'active')), ...m.older.map((r) => one(r, 'older'))]
  return { kept, ids, pinned, replacing }
}

/* ── the pass, from the record (lead, 6 Dec) ── */
/** Can teach: the strongest proven skill; else the one they rate themselves highest on (goal skills first), still on their word */
export function teachOf(topics: ApiTopic[]): { topic: string; proven: boolean } | null {
  const proven = topics.filter((t) => t.state === 'proven').sort((a, b) => (b.bar?.value ?? 0) - (a.bar?.value ?? 0))
  if (proven[0]) return { topic: proven[0].name, proven: true }
  const said = topics
    .filter((t) => t.state === 'you_said_so' && (t.claimed_level ?? 0) > 0)
    .sort((a, b) => (b.claimed_level ?? 0) - (a.claimed_level ?? 0) || Number(b.for_goal) - Number(a.for_goal))
  return said[0] ? { topic: said[0].name, proven: false } : null
}
/** In Plux's words: their own words from onboarding when kept, else one thing Plux keeps about them, pinned first, how they learn before the rest */
const INTRO_ORDER: ApiMemory['type'][] = ['learning', 'about', 'goals']
export function introOf(active: ApiMemory[]): string | null {
  const own = active.find((r) => r.name === 'in-their-words')
  if (own?.description) return own.description
  const rows = active
    .filter((r) => INTRO_ORDER.includes(r.type))
    .sort((a, b) => Number(b.pinned) - Number(a.pinned) || INTRO_ORDER.indexOf(a.type) - INTRO_ORDER.indexOf(b.type))
  return rows[0]?.description ?? null
}

/* ── loaders ── */
const underTest = () => typeof process !== 'undefined' && !!process.env?.VITEST

export async function loadModel() {
  const m = await liveOr(() => get<ApiModel>(`${base()}/model`), null, 'you: model')
  if (!m.data) return
  /* HEAD mounts levels_router at /engine2/{sid}/levels (prefix "/engine2", no /api in main.py); the running stack
     serves /api/engine2/{sid}/levels. Try HEAD's path, then the old one, then none (beliefs still load, without the level line).
     GAP: next.config.ts only proxies /api/*, so HEAD's path 404s through the dev proxy; needs an /api prefix on the
     router (backend) or a rewrite (frontend). */
  const s = encodeURIComponent(sid())
  const lv = await liveOr(() => get<ApiLevels>(`/engine2/${s}/levels`).catch(() => get<ApiLevels>(`/api/engine2/${s}/levels`)), null, 'you: levels')
  const { list, seeds, names } = toBeliefs(m.data, lv.data)
  if (list.length) {
    /* the store first, then the list, so a section never draws a live id without its state */
    record.beliefs = seeds
    live.names = names
    live.beliefs = list
  }
  const teach = teachOf(m.data.topics)
  if (teach) you.over.teach = teach
  const p = toProof(m.data.evidence)
  live.heat = p.heat
  live.proofs = p.proofs
  live.from.model = true
}

export async function loadMemory() {
  const m = await liveOr(() => get<ApiMemoryList>(`${base()}/memory`), null, 'you: memory')
  if (!m.data) return
  const { kept, ids, pinned, replacing } = toKept(m.data)
  live.memIds = ids
  live.pinned = pinned
  live.replacing = replacing
  record.kept = kept
  record.paused = m.data.paused
  const intro = introOf(m.data.active)
  if (intro) you.over.intro = intro
  // GAP: no "still true?" route; the sample ask only shows for sample fact k3, so it hides on live memory
  live.from.memory = true
}

let started = false
/** start every loader once per page; idempotent, so any of the lane's components can call it on mount */
export function loadYou() {
  if (started || underTest()) return
  started = true
  void loadModel().then(() => loadPrefs())
  void loadPass()
  void loadMemory()
}

/* ── memory actions: live ids call the route then re-read (PATCH and confirm change ids); sample ids stay local ── */
const idOf = (k: string) => live.memIds[k]
/** each memory action in the refusal line's words ("Couldn't save …") */
const SAID: Record<string, string> = { confirm: 'Couldn’t keep that.', reject: 'Couldn’t drop that.', edit: 'Couldn’t save your edit.', forget: 'Couldn’t forget that.', 'forget-all': 'Couldn’t forget everything.', pin: 'Couldn’t change the pin.', pause: 'Couldn’t change Remember new things.' }
/** the pause switch sits in How I remember; every other action is on a row at the top of Keeps */
const AT = (label: string) => (label === 'pause' ? 'keeps' : 'memory') as 'keeps' | 'memory'
async function act(label: string, run: () => Promise<unknown>): Promise<boolean> {
  try {
    await run()
    cleared(AT(label))
    return true
  } catch (e) {
    console.warn(`[funda] you: ${label} failed`, e)
    refused(SAID[label] ?? 'Couldn’t save that.', e, AT(label))
    return false
  } finally {
    await loadMemory()
  }
}

export async function keepK(k: string) {
  const id = idOf(k)
  if (id == null) return keep(k)
  await act('confirm', () => post(`${base()}/memory/${id}/confirm`))
}
export async function declineK(k: string) {
  const id = idOf(k)
  if (id == null) return decline(k)
  /* GAP: no backend discard route for a "would replace X" proposal. reject keeps it as its own memory
     (memory_store.reject) and DELETE tombstones the name and scrubs its words from chat (forget.py), both wrong for
     "Don't keep". Keeps hides the button on those rows; this guard makes sure nothing is sent if it is reached. */
  if (live.replacing[k]) return
  await act('reject', () => post(`${base()}/memory/${id}/reject`))
}
/** true once the edit is saved (sample: at once); false leaves the editor open with what was typed */
export async function editK(k: string, fact: string): Promise<boolean> {
  const id = idOf(k)
  if (id == null) { edit(k, fact); return true }
  if (!fact.trim()) return false
  return act('edit', () => api(`${base()}/memory/${id}`, { method: 'PATCH', json: { description: fact.trim().slice(0, 150) } }))
}
export async function forgetK(k: string) {
  const id = idOf(k)
  if (id == null) return forget(k)
  const fact = record.kept.find((x) => x.id === k)?.fact
  const ok = await act('forget', () => api(`${base()}/memory/${id}`, { method: 'DELETE' }))
  /* the receipt only once it's done */
  if (ok && fact) record.receipt = `Forgot “${fact}”. It’s out of every chat and plan.`
}
export async function forgetAllK() {
  if (!live.from.memory) return forgetAll()
  const n = record.kept.length
  const ok = await act('forget-all', () => post(`${base()}/memory/forget-all`))
  if (ok) record.receipt = `Forgot all ${n}. Out of every chat, summary and plan.`
}
export async function pinK(k: string, on: boolean) {
  const id = idOf(k)
  if (id == null) return
  await act('pin', () => post(`${base()}/memory/${id}/pin`, { on }))
}
export async function pauseK(on: boolean) {
  if (!live.from.memory) { record.paused = on; return }
  await act('pause', () => post(`${base()}/memory/pause`, { on }))
}
/** the student's copy: the backend's export when live, else the sample's */
export async function downloadK() {
  if (!live.from.memory) return download()
  const r = await liveOr(() => get<unknown>(`${base()}/memory/export`), null, 'you: export')
  if (!r.data || typeof document === 'undefined' || !URL.createObjectURL) return
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([JSON.stringify(r.data, null, 2)], { type: 'application/json' }))
  a.download = 'what-plux-keeps.json'
  a.click()
  URL.revokeObjectURL(a.href)
}
