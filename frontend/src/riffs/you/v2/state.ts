/**
 * You v1's shell state: which side of the pass is up, which part of the record is open, and the pass's own face.
 * The record's contents live in record.ts (the sections lane); this file is only the object the student holds.
 */
import { proxy } from 'valtio'
import { strictLive } from '@/api/client'
import type { CardFace } from '@/base/pass/badge'
import { BELIEFS, HEAT, heatBranch, proofsOn, type Belief, type Branch } from './data'

export type Side = 'front' | 'back'
export type SectionId = 'beliefs' | 'proof' | 'keeps' | 'record' | 'rewards' | 'shop' | 'settings'

/** a line on the pass the student can show or keep off it */
export type Field = 'line' | 'intro' | 'tags' | 'teach' | 'heading' | 'term' | 'days'

/** The pass as onboarding left it (the same answers, the same words). Grades and the record never go on it. */
export const FULL: Required<CardFace> = {
  name: 'Riya',
  line: 'B.Tech CSE · year 3',
  intro: 'Wants to build the thing, not support it.',
  tags: ['Backend', 'Systems', 'Chess'],
  teach: { topic: 'Code review', proven: false },
  heading: 'Backend at a product company',
  term: '2026–27 · odd sem',
  days: { kept: 3, target: 4 },
}

export const FIELDS: { k: Field; word: string }[] = [
  { k: 'heading', word: 'Going for' },
  { k: 'teach', word: 'Can teach' },
  { k: 'days', word: 'This week' },
  { k: 'tags', word: 'Into' },
  { k: 'intro', word: 'In Plux’s words' },
  { k: 'line', word: 'Course and year' },
  { k: 'term', word: 'Term' },
]

export const you = proxy({
  side: 'front' as Side,
  section: 'proof' as SectionId,
  /** the page is mid-turn: the old side is still drawn under the moving edge */
  turning: false,
  shown: { line: true, intro: true, tags: true, teach: true, heading: true, term: true, days: true } as Record<Field, boolean>,
  /** the field the student last changed, so the pass and its row can both answer */
  touched: null as Field | null,
  /** what the server knows of the student, laid over the sample pass (name, course line, goal, this week) */
  over: {} as Partial<typeof FULL>,
  /** set once GET /api/students answers for this student: the pass then shows only what the server knows, never the sample Riya */
  live: false,
  /** the student's current semester and weekly hours, from GET /api/students (live only) */
  semester: null as number | null,
  hours: null as number | null,
  /** live: where the seal line's card comes from ("from your diagnostic, 1 Nov 2026 · 92%", "you said intermediate") */
  teachNote: '' as string,
})
/** the word a line goes by: live, the seal line is the student's strongest proven card, or the card they claimed */
export const wordOf = (k: Field, w: string): string => (k === 'teach' && you.live && you.over.teach?.label ? you.over.teach.label.split(' · ')[0]! : w)

/** no sample line in live mode: a field the server doesn't know stays empty (and off the pass) */
const BLANK: Required<CardFace> = { name: '', line: '', intro: '', tags: [], teach: { topic: '', proven: false }, heading: '', term: '', days: { kept: 0, target: 4 } }
/** the pass's lines: the sample (backend down), or live: only what the server filled in */
/* strict live (the demo build): only the student's own lines, even while the student list is still loading */
export const full = (): Required<CardFace> => ({ ...(you.live || strictLive() ? BLANK : FULL), ...you.over })

/** does the pass have this line to show? Live, an empty line is hidden: "Into" and the seal line show once the
 *  student's own cards fill them (loadPass: /model's proven and claimed cards, /pass's tags) */
export function has(k: Field): boolean {
  if (!you.live) return !strictLive()
  const v = full()[k]
  if (k === 'tags') return !!you.over.tags?.length
  if (k === 'teach') return !!you.over.teach?.topic
  if (k === 'days') return you.over.days != null
  return typeof v === 'string' ? v !== '' : true
}
/** the lines the pass can show right now */
export const fields = () => FIELDS.filter(({ k }) => has(k))

/** the face the pass draws: only what the student chose to show */
export function face(): CardFace {
  const all = full()
  const f: CardFace = { name: all.name }
  for (const { k } of fields()) if (you.shown[k]) (f as Record<string, unknown>)[k] = all[k]
  return f
}

export const act = {
  turn(to: Side = you.side === 'front' ? 'back' : 'front') { you.side = to },
  open(id: SectionId) { you.section = id },
  toggle(k: Field) { you.shown[k] = !you.shown[k]; you.touched = k },
}

/* ── live data (integration first draft, wbs/3.14): what the backend returned, else the sample ──
 * The loaders that fill this live in api.ts. Sections read through the helpers below, so with the backend down
 * (or under vitest) every one of them answers exactly as the sample did. */

export interface LiveProof { skill: string; what: string; branch: Branch }
export const live = proxy({
  /** null: sample. Set once GET /api/students/{sid}/model answers. */
  beliefs: null as Belief[] | null,
  names: {} as Record<string, string>,
  /** proofs per strip day (0..4) and what they were; null: sample */
  heat: null as number[] | null,
  proofs: null as LiveProof[][] | null,
  /** live memory ids: the Kept id on screen -> the backend's numeric id */
  memIds: {} as Record<string, number>,
  pinned: {} as Record<string, boolean>,
  /** proposals that would replace another memory: the backend's reject keeps those as their own memory */
  replacing: {} as Record<string, boolean>,
  /** which parts came from the backend, for the report and a dev glance */
  from: { model: false, memory: false },
})

const SAMPLE_NAME: Record<string, string> = { recursion: 'Recursion', bst: 'Search trees', arrays: 'Arrays', sched: 'Scheduling', git: 'Code review', graphs: 'Graphs', project: 'A deployed project' }
export const beliefs = (): Belief[] => live.beliefs ?? BELIEFS
export const beliefOf = (id: string): Belief | null => beliefs().find((b) => b.id === id) ?? null
export const nameOf = (id: string): string => live.names[id] ?? SAMPLE_NAME[id] ?? id
export const heatAt = (i: number): number => (live.heat ? live.heat[i] : HEAT[i]) ?? 0
export const heatTotal = (): number => (live.heat ?? HEAT).reduce((a, b) => a + b, 0)
export const proofsAt = (i: number): LiveProof[] => (live.proofs ? live.proofs[i] ?? [] : proofsOn(i))
// GAP: no route gives a topic's branch (Data structures, Systems...); live days all read as the first branch.
export const branchAt = (i: number): Branch => (live.proofs ? live.proofs[i]?.[0]?.branch ?? 'Data structures' : heatBranch(i))

/** the "Prove it · 60 s" claim offer is one sample (Heaps): no route lists a student's open claims, so live it never shows */
export const claimShown = (): boolean => !you.live && live.beliefs === null
/** the term the student is in: live from the server, else the sample's Sem 5 */
export const nowTerm = (): string => `Sem ${you.live ? you.semester ?? 0 : 5}`
