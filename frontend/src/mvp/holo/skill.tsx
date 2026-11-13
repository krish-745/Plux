/** Opening one of Funda's skill cards: its big face, its foil by proof state and an edge in its own colour. */
import SkillCard from '@/base/SkillCard'
import { PROOF_WORD, type Proof, type Skill } from '@/base/journey'
import { FOIL } from './foil'
import { openCard } from './OpenCard'

const EDGE: Record<Proof, string> = {
  proven: 'color-mix(in srgb, var(--c-pis) 55%, #000)',
  practising: 'color-mix(in srgb, var(--c-blue) 55%, #000)',
  fading: 'color-mix(in srgb, var(--c-lav) 55%, #000)',
  new: 'color-mix(in srgb, var(--paper) 18%, var(--ground))',
  claimed: 'color-mix(in srgb, var(--paper) 12%, var(--ground))'
}

/** the props a HoloCard needs to show a skill card as itself */
export const holoOf = (s: Skill) => ({ foil: FOIL[s.proof], edge: EDGE[s.proof] })

export function openSkill(from: Element, skill: Skill, rot?: number) {
  openCard(from, { face: <SkillCard skill={skill} big />, label: `${skill.t}, ${PROOF_WORD[skill.proof]}`, rot, ...holoOf(skill) })
}
