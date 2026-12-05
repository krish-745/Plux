/**
 * Opening one of Funda's skill cards: it flies out showing the face it has where it sits, then turns over to its back.
 * The back is the big SkillCard for now; the UI thread's K5 renders the real back (bar, evidence, courses, resources,
 * next check) into `back` here. Its foil follows its proof state and its edge is its own colour.
 */
import SkillCard from '@/base/SkillCard'
import { PROOF_WORD, type Proof, type Skill } from '@/base/journey'
import { FOIL } from './foil'
import { openCard } from './OpenCard'
import { look } from '@/base/look'

const EDGE: Record<Proof, string> = {
  proven: 'color-mix(in srgb, var(--c-pis) 55%, #000)',
  practising: 'color-mix(in srgb, var(--c-blue) 55%, #000)',
  fading: 'color-mix(in srgb, var(--c-lav) 55%, #000)',
  new: 'color-mix(in srgb, var(--paper) 18%, var(--ground))',
  claimed: 'color-mix(in srgb, var(--paper) 12%, var(--ground))'
}

/** the props a HoloCard needs to show a skill card as itself */
export const holoOf = (s: Skill) => (look.look === 'ascii' ? { foil: 'none' as const, edge: 'var(--paper)', calm: true } : { foil: FOIL[s.proof], edge: EDGE[s.proof] })

/** the open card's two sides for a skill: the face it has where it sits, and its back */
export const sidesOf = (skill: Skill) => ({ front: <SkillCard skill={skill} />, back: <SkillCard skill={skill} big />, label: `${skill.t}, ${PROOF_WORD[skill.proof]}` })

export function openSkill(from: Element, skill: Skill, rot?: number) {
  openCard(from, { ...sidesOf(skill), rot, ...holoOf(skill) })
}
