/**
 * A card's small tags (MOD-08, R-229): what the graph knows about it that a student can't see from the card alone.
 * "Counts for {n} goals", "Opens {n} cards", "In {n} of our {m} past papers", and "Goal asks for {level}".
 * All counted by code from the journey store. Never more than three, so a card never turns into a label sheet.
 */
import { PAPER_SETS, papersLine } from './planRules'
import { PERSONAS, activeBranches, asksFor, skillsOf, type Proof, type Skill } from '@/base/journey'

export interface Tag { kind: 'asks' | 'goals' | 'opens' | 'papers'; text: string }

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`

/** How many journeys hold a card of the same name (the same skill under two goals). */
export function goalsFor(s: Pick<Skill, 't'>) {
  return Object.values(PERSONAS).filter((p) => p.branches.some((b) => [...b.skills, b.more].some((x) => x.t === s.t))).length
}

/** Cards that wait on this one: every card in a branch that needs this card's branch, while this one isn't proven. */
export function opensFor(s: Pick<Skill, 'id'>, proof: Proof) {
  if (proof === 'proven') return 0
  const branches = activeBranches()
  const mine = branches.find((b) => skillsOf(b).some((x) => x.id === s.id) || b.more.id === s.id)
  if (!mine) return 0
  return branches.filter((b) => b.needs?.includes(mine.id)).reduce((n, b) => n + skillsOf(b).length, 0)
}

export function tagsFor(s: Skill, proof: Proof = s.proof): Tag[] {
  const out: Tag[] = []
  const asks = asksFor(s, proof)
  if (asks) out.push({ kind: 'asks', text: asks })
  const goals = goalsFor(s)
  if (goals > 1) out.push({ kind: 'goals', text: `Counts for ${goals} goals` })
  const opens = opensFor(s, proof)
  if (opens > 0) out.push({ kind: 'opens', text: `Opens ${plural(opens, 'card', 'cards')}` })
  /* EXM-01's gate: 3+ dated papers, asked twice, spot check passed. Otherwise the line doesn't appear. */
  const papers = s.papers ? papersLine(s.papers[0], { ...PAPER_SETS.placement!, dated: s.papers[1] }) : null
  if (papers) out.push({ kind: 'papers', text: papers })
  return out.slice(0, 3)
}
