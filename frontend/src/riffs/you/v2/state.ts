/**
 * You v1's shell state: which side of the pass is up, which part of the record is open, and the pass's own face.
 * The record's contents live in record.ts (the sections lane); this file is only the object the student holds.
 */
import { proxy } from 'valtio'
import type { CardFace } from '@/base/pass/badge'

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
})

/** the face the pass draws: only what the student chose to show */
export function face(): CardFace {
  const f: CardFace = { name: FULL.name }
  for (const { k } of FIELDS) if (you.shown[k]) (f as Record<string, unknown>)[k] = FULL[k]
  return f
}

export const act = {
  turn(to: Side = you.side === 'front' ? 'back' : 'front') { you.side = to },
  open(id: SectionId) { you.section = id },
  toggle(k: Field) { you.shown[k] = !you.shown[k]; you.touched = k },
}
