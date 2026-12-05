/*
 * NB-03, NB-10: a course's contents run course → unit → skill. The unit is the skill's parent unit in the course graph
 * (`Skill.unit`); a skill with none is filed under the course's "Other" unit. Goals and mixes have no units: one flat group.
 * Code only, no model.
 */
import { OTHER_UNIT, unitOf, type Blk, type Book } from './data'

export interface Section { skill: string; blocks: Blk[] }
export interface UnitGroup { unit: string | null; sections: Section[] }

/** Units in the order the syllabus first reaches them, "Other" last. A non-course book is one group with no unit. */
export function unitsOf<S extends { skill: string }>(book: Pick<Book, 'kind'>, sections: S[]): { unit: string | null; sections: S[] }[] {
  if (book.kind !== 'course') return sections.length ? [{ unit: null, sections }] : []
  const order: string[] = []
  const by = new Map<string, S[]>()
  for (const s of sections) {
    const u = unitOf(s.skill)
    if (!by.has(u)) {
      by.set(u, [])
      order.push(u)
    }
    by.get(u)!.push(s)
  }
  order.sort((a, b) => Number(a === OTHER_UNIT) - Number(b === OTHER_UNIT))
  return order.map((unit) => ({ unit, sections: by.get(unit)! }))
}
