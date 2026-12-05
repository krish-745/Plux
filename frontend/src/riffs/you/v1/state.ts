/**
 * You v1's shell state: which side of the pass is up, which part of the record is open, and the pass's own face.
 * The record's contents live in record.ts (the sections lane); this file is only the object the student holds.
 */
import { proxy } from 'valtio'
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
})

/** the pass's lines: the sample, with whatever the server filled in */
export const full = (): Required<CardFace> => ({ ...FULL, ...you.over })

/** the face the pass draws: only what the student chose to show */
export function face(): CardFace {
  const all = full()
  const f: CardFace = { name: all.name }
  for (const { k } of FIELDS) if (you.shown[k]) (f as Record<string, unknown>)[k] = all[k]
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
