import { describe, expect, it } from 'vitest'
import { missStart, stampFor, verdict } from './arc'
import { STOCK } from './stock'

describe('check first, then the lesson (LOOP-29)', () => {
  it('a passed opening check plus the unseen variant proves the card without the lesson', () => {
    expect(verdict([{ what: 'Checked first', strength: 'strong', right: true }, { what: 'On your own', strength: 'strong', right: true }])).toBe('proven')
  })
  it('a pass alone is not proof yet', () => {
    expect(verdict([{ what: 'Checked first', strength: 'strong', right: true }])).toBe('practising')
  })
  it('a miss counts for nothing and starts at the step that builds the drawing', () => {
    expect(verdict([{ what: 'Checked first', strength: 'weak', right: false }])).toBe('unchanged')
    for (const s of STOCK) {
      const at = missStart(s)
      expect(s.beats[at]!.ask, s.card).toBeUndefined()
      if (s.beats.some((b) => b.draw?.length)) expect(s.beats[at]!.draw?.length, s.card).toBeGreaterThan(0)
    }
  })
})

describe('stamps (ECO-11)', () => {
  const first = { what: 'Checked first', strength: 'strong' as const, right: true }
  it('a clean opening check is First try', () => expect(stampFor([first], false, false)).toBe('First try'))
  it('a claim then proved is Called it', () => expect(stampFor([first], true, true)).toBe('Called it'))
  it('help means no stamp', () => expect(stampFor([{ what: 'Your turn', strength: 'medium', right: true }], false, false)).toBeNull())
})
