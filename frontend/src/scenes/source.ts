/**
 * Where a lesson comes from (BRD-10, BRD-14). A generator (the backend, once it exists) writes a scene for this
 * student; it is validated, retried once, and after two failures the student gets the verified stock scene.
 * The frontend has no generator of its own and never calls a model: until the backend is wired, `generate` is absent
 * and every lesson is the stock scene, labelled as such.
 */
import { stockFor } from './stock'
import type { Scene } from './types'
import { validateScene } from './validate'

export interface Student { goal: string; level: 'new' | 'practising' | 'review'; mistakes: string[] }
export type Generate = (card: string, student: Student) => Promise<unknown>
export interface Loaded { scene: Scene; origin: 'live' | 'stock'; tries: number; errors: string[]; cached?: boolean }
/** BRD-20: what the pipeline is doing now, so the Board can name the step it's on (04b §A.6). */
export type LoadStep = 'write' | 'check' | 'repair' | 'fallback'

/* BRD-20, R-139: a written scene is kept per card and level, so a second visit opens at once and replays exactly.
 * 04b keys it on (card, level, language, scene_version, seed); this build has one language and no seed yet. The
 * cache lives for the session; the backend keeps the durable copy. */
export const SCENE_VERSION = 1
const cache = new Map<string, Scene>()
const keyOf = (card: string, s: Student) => `${card}|${s.level}|v${SCENE_VERSION}`
export const isCached = (card: string, s: Student) => cache.has(keyOf(card, s))
export const clearSceneCache = () => cache.clear()

export async function loadScene(card: string, student: Student, generate?: Generate, onStep?: (s: LoadStep) => void): Promise<Loaded | null> {
  const errors: string[] = []
  let tries = 0
  const hit = cache.get(keyOf(card, student))
  if (hit) return { scene: hit, origin: 'live', tries: 0, errors, cached: true }
  if (generate) {
    for (; tries < 2; tries++) {
      try {
        onStep?.(tries ? 'repair' : 'write')
        const raw = await generate(card, student)
        onStep?.('check')
        const checked = validateScene(raw)
        if (checked.ok && checked.scene.card === card) {
          cache.set(keyOf(card, student), checked.scene)
          return { scene: checked.scene, origin: 'live', tries: tries + 1, errors }
        }
        errors.push(...(checked.ok ? ['Scene was for another card'] : checked.errors))
      } catch (e) {
        errors.push((e as Error).message || 'The generator failed')
      }
    }
  }
  const stock = stockFor(card)
  if (generate) onStep?.('fallback')
  return stock ? { scene: stock, origin: 'stock', tries, errors } : null
}

/** R-139: when a plan is made or a lesson opens, write the next two cards ahead, one at a time, so they open cached.
 *  A card that fails falls back to stock when it is opened; nothing here shows an error. */
export async function prewarm(cards: string[], student: Student, generate?: Generate) {
  if (!generate) return []
  const done: string[] = []
  for (const card of cards.filter((c) => !isCached(c, student)).slice(0, 2)) {
    const l = await loadScene(card, student, generate)
    if (l?.origin === 'live') done.push(card)
  }
  return done
}
