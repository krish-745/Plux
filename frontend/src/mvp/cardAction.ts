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

/** The open card's one button: the chip's verb with its object, so it reads as an action (R3). */
export function actionLabel(skill: Pick<Skill, 'id' | 'weight' | 'price'>, proof: Proof) {
  if (skill.price && proof === 'new') return 'Unlock it'
  return { fading: 'Review it', practising: 'Practise it', proven: 'Keep it fresh', claimed: 'Prove it', new: 'Start it' }[proof]
}

/** What a student must show for the card to count as proven (CARD rules: strong evidence, then once more later). */
export const BAR = 'Right on your own, no hints, then once more a week later'

/** When the card next asks for a check, in plain words. */
export function nextCheck(skill: Pick<Skill, 'id' | 'weight' | 'price'>, proof: Proof) {
  const { cost } = cardAction(skill, proof)
  if (skill.price && proof === 'new') return 'Unlock it to see its first check'
  return {
    fading: `Today: a ${cost} review`,
    practising: `Next: step ${cost}`,
    proven: `In about a week: a ${cost} recall`,
    claimed: `Any time: a ${cost} check`,
    new: `When you start: a ${cost} first look`
  }[proof]
}
