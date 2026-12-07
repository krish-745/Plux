/** Readiness per journey (CARD-13): the weighted share of a journey's cards that are proven. Stretch cards and cards code can't test (DAT-02) don't count. */
import { NAMES, PERSONAS, PROOF_VALUE as VALUE, WEIGHT, testable, type PersonaId } from '@/base/journey'

export function readinessOf(id: PersonaId) {
  let got = 0
  let all = 0
  for (const b of PERSONAS[id].branches)
    for (const s of b.skills) {
      if (s.weight === 'stretch' || !testable(s)) continue
      all += WEIGHT[s.weight]
      got += WEIGHT[s.weight] * VALUE[s.proof]
    }
  return all ? Math.round((got / all) * 100) : 0
}
/** The two sample journeys one student holds while exploring (the Fork's names for them). */
export const JOURNEY_NAME: Record<PersonaId, string> = NAMES
