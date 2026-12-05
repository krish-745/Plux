/* The bridge from the app's skill data (src/base/journey: Skill, its proof, tally, papers and courses) to the design system's cards.
   Screens hand a journey Skill here and get the card's set entry, its rung and its detail, so a card shows the student's own numbers.
   Journey ids that differ from the card set's are mapped by hand; the rest match by id or by name. */
import { levelOf, type Skill } from '../journey'
import { SET, type SetCard } from './set'
import type { Detail, Proof } from './SkillCard'

const ALIAS: Record<string, string> = {
  bst: 'search_trees', sched: 'scheduling', sql: 'databases', net: 'networks', git: 'code_review', project: 'deployed_project',
  timed: 'timed_sets', mocks: 'mock_rounds', prob: 'probability', stats: 'statistics', linalg: 'linear_algebra',
}

/** The card for a journey skill. A skill the set has no art for yet still gets a card, drawn from its own name. */
export function cardOf(s: Pick<Skill, 'id' | 't'>): SetCard {
  const id = ALIAS[s.id] ?? s.id
  return SET.find((k) => k.id === id) ?? SET.find((k) => k.name.toLowerCase() === s.t.toLowerCase()) ?? { id: s.id, name: s.t, family: 'code', deep: false, art: false }
}

/** The rung: a claim is not started (PRN-01), practising is in progress, fading is shaky, proven is proven or advanced. */
export function proofOf(s: Pick<Skill, 'proof' | 'advanced'>): Proof {
  if (s.proof === 'proven') return s.advanced ? 'advanced' : 'proven'
  if (s.proof === 'practising') return 'progress'
  if (s.proof === 'fading') return 'shaky'
  return 'new'
}

const WEIGHT: Record<string, string> = { core: 'Core', support: 'Support', stretch: 'Stretch' }
const MOVES: Record<string, string[]> = {
  recursion: ['Find the base case', 'Trace the call stack', 'Turn a loop into recursion'],
  arrays: ['Two pointers', 'Prefix sums', 'In-place swaps'],
  search_trees: ['Insert and find', 'Walk in order', 'Delete a node'],
  graphs: ['BFS and DFS', 'Shortest paths', 'Spot a cycle'],
}

/** The card's lower half and back from the student's own record: the checks done, their score, the papers it shows up in. */
export function detailOf(s: Skill): Detail {
  const c = cardOf(s)
  const p = proofOf(s)
  const done = p === 'new' ? 0 : p === 'progress' || p === 'shaky' ? 1 : p === 'proven' ? 2 : 3
  const level = levelOf(s, s.proof)
  const t = s.tally
  return {
    moves: MOVES[c.id] ?? ['Quick check', 'Timed set', c.deep ? 'Mock round' : 'Board check'],
    done,
    foot: [
      ['Score', t ? `${t.right} of ${t.total}` : 'Not yet'],
      ['Past papers', s.papers ? `${s.papers[0]} of ${s.papers[1]}` : 'None'],
      ['Counts as', WEIGHT[s.weight] ?? 'Core'],
    ],
    course: s.courses.map((k) => k.code).join(' · '),
    record: [s.ev, ...(level ? [`Level: ${level}`] : [])],
    next: p === 'advanced' ? 'Keep it fresh with a recall' : p === 'proven' ? 'A timed set for Advanced' : p === 'shaky' ? 'One review to hold it' : 'A quick check · 5 min',
  }
}
