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
export interface Loaded { scene: Scene; origin: 'live' | 'stock'; tries: number; errors: string[] }

export async function loadScene(card: string, student: Student, generate?: Generate): Promise<Loaded | null> {
  const errors: string[] = []
  let tries = 0
  if (generate) {
    for (; tries < 2; tries++) {
      try {
        const checked = validateScene(await generate(card, student))
        if (checked.ok && checked.scene.card === card) return { scene: checked.scene, origin: 'live', tries: tries + 1, errors }
        errors.push(...(checked.ok ? ['Scene was for another card'] : checked.errors))
      } catch (e) {
        errors.push((e as Error).message || 'The generator failed')
      }
    }
  }
  const stock = stockFor(card)
  return stock ? { scene: stock, origin: 'stock', tries, errors } : null
}
