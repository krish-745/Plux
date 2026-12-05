/* Sample card detail for the design system's cards. Recursion has its own micro-skills; the rest show the three ways a skill
   gets proven. Screens pass real detail from the backend's shapes; this only stands in until they do. Nothing here talks to a backend. */
import { FAMILIES, SET, type SetCard } from './set'
import type { Detail, Proof } from './SkillCard'

export function sampleDetail(c: SetCard, proof: Proof): Detail {
  const done = proof === 'new' ? 0 : proof === 'progress' || proof === 'shaky' ? 1 : proof === 'proven' ? 2 : 3
  const kin = SET.filter((k) => k.family === c.family)
  const before = kin[Math.max(0, kin.indexOf(c) - 1)]
  if (c.id === 'recursion')
    return {
      moves: ['Find the base case', 'Trace the call stack', 'Turn a loop into recursion'],
      done,
      foot: [['Stands on', 'Arrays'], ['Shaky on', 'Deep stacks'], ['Counts for', '2 goals']],
      course: 'CS 201',
      record: done ? ['Quick check · 9 of 11 · 5 Dec', 'Timed set · 6 of 8 · 3 Dec', 'Board · traced fib(4) · 1 Dec'].slice(0, done) : [],
      next: done >= 3 ? 'Keep it fresh · recall in 9 days' : 'Turn a loop into recursion · 12 min',
    }
  return {
    moves: ['Quick check', 'Timed set', c.deep ? 'Mock round' : 'Board check'],
    done,
    foot: [['Stands on', before && before.id !== c.id ? before.name : 'Nothing'], ['Shaky on', done >= 2 ? 'Speed' : 'Not yet'], ['Counts for', c.deep ? 'Deep goal' : '1 goal']],
    course: FAMILIES.find((f) => f.key === c.family)?.name ?? '',
    record: done ? ['Quick check · 7 of 9 · 4 Dec', 'Timed set · 5 of 8 · 2 Dec'].slice(0, done) : [],
    next: done >= 3 ? 'Keep it fresh · recall in 9 days' : `${c.deep ? 'Mock round' : 'Board check'} · 10 min`,
  }
}

export const skill = (id: string): SetCard => (SET.find((k) => k.id === id) ?? SET[0])!
