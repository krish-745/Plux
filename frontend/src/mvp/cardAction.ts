/**
 * What clicking a card does, and what it costs (review K3): the verb and the price a student weighs before they click.
 * A pure rule on the card's state, so the hover chip, the phone chip and the open card can't disagree.
 */
import type { Proof, Skill } from '@/base/journey'

/** Where a card in practice is up to: its step out of five. Sample data until lessons report their own place. */
const STEP: Record<string, number> = { bst: 3, sched: 4, interviews: 2, priority: 3 }
const START_MIN = { core: 6, support: 5, stretch: 8 } as const

export interface CardAction {
  verb: string
  cost: string
  /** Due now: the strongest tone, and on a phone the chip shows without a hover. */
  due: boolean
  /** In progress or due: on a phone the chip shows without a hover (K4). */
  needs: boolean
}

export function cardAction(skill: Pick<Skill, 'id' | 'weight' | 'price'>, proof: Proof): CardAction {
  if (skill.price && proof === 'new') return { verb: 'Open', cost: `⚡${skill.price}`, due: false, needs: false }
  switch (proof) {
    case 'fading':
      return { verb: 'Review', cost: '2 min', due: true, needs: true }
    case 'practising':
      return { verb: 'Continue', cost: `${STEP[skill.id] ?? 2} of 5`, due: false, needs: true }
    case 'proven':
      return { verb: 'Keep fresh', cost: '1 min', due: false, needs: false }
    case 'claimed':
      return { verb: 'Prove it', cost: '4 min', due: false, needs: false }
    default:
      return { verb: 'Start', cost: `${START_MIN[skill.weight]} min`, due: false, needs: false }
  }
}
