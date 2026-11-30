/**
 * How hard Plux thinks, and in which language (R-046, MDL-01 to MDL-04, PLX-09). Pure rules, no model.
 * The student picks an effort for chat; grading, plans and lesson writing never run below their floor (MDL-04),
 * and nothing here changes the plan (PLX-09).
 */
import { proxy } from 'valtio/vanilla'

export type Effort = 'quick' | 'balanced' | 'deep'
export const EFFORTS: { id: Effort; label: string; firstWords: string; what: string }[] = [
  { id: 'quick', label: 'Quick', firstWords: 'about 1 s', what: 'Short answers, first words in about 1 s.' },
  { id: 'balanced', label: 'Balanced', firstWords: 'about 2 s', what: 'Thinks a little first. First words in about 2 s.' },
  { id: 'deep', label: 'Deep', firstWords: 'about 6 s', what: 'Thinks longest, for hard questions. First words in about 6 s.' }
]
const RANK: Record<Effort, number> = { quick: 0, balanced: 1, deep: 2 }

/** The calls a student's effort can reach, and each one's floor (MDL-03, MDL-04). Only chat may go below Balanced. */
export type Task = 'chat' | 'grading' | 'plan' | 'lesson'
export const FLOOR: Record<Task, Effort> = { chat: 'quick', grading: 'balanced', plan: 'balanced', lesson: 'balanced' }

export function effortFor(task: Task, chosen: Effort): Effort {
  return RANK[chosen] >= RANK[FLOOR[task]] ? chosen : FLOOR[task]
}

/**
 * The models the server found at start-up (MDL-01). The menu shows only when there is more than one, so on the
 * sample there is none. `?models=2` shows the two-model case.
 */
export function models(search = typeof location === 'undefined' ? '' : location.search): string[] {
  const n = Number(new URLSearchParams(search).get('models') ?? 1)
  return ['GPT-5.2', 'GPT-5.2 mini', 'Local model'].slice(0, Math.max(1, Math.min(3, n || 1)))
}

export const LANGUAGES = [
  { id: 'en', label: 'English' },
  { id: 'hinglish', label: 'Hinglish' }
] as const
export type Language = (typeof LANGUAGES)[number]['id']

export const settings = proxy({ effort: 'balanced' as Effort, model: 'GPT-5.2', language: 'en' as Language })
