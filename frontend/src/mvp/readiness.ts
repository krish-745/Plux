/** Readiness per journey (CARD-13): the weighted share of a journey's cards that are proven. Stretch cards don't count. */
import { PERSONAS, WEIGHT, type PersonaId } from '@/base/journey'

const VALUE = { new: 0, claimed: 0.1, practising: 0.4, fading: 0.7, proven: 1 }
export function readinessOf(id: PersonaId) {
  let got = 0
  let all = 0
  for (const b of PERSONAS[id].branches)
    for (const s of b.skills) {
      if (s.weight === 'stretch') continue
      all += WEIGHT[s.weight]
      got += WEIGHT[s.weight] * VALUE[s.proof]
    }
  return all ? Math.round((got / all) * 100) : 0
}
/** The two sample journeys one student holds while exploring (the Fork's names for them). */
export const JOURNEY_NAME: Record<PersonaId, string> = { sde: 'Backend engineer', pm: 'Product founder' }
