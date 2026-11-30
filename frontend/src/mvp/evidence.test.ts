import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { LEVEL_UP, evidenceFor, levelUpFor, meetsBar, proofOf, record } from './evidence'
import { resetAll } from './log'

afterEach(() => resetAll())
const proof = (id: string) => Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => b.skills).find((s) => s.id === id)!.proof

describe('the proof rule (CARD-03..11)', () => {
  it('one strong pass is not enough; two strong, one unseen and alone, proves', () => {
    record({ card: 'graphs', what: 'Your turn', strength: 'strong', item: 'turn', right: true })
    expect(proof('graphs')).toBe('practising')
    record({ card: 'graphs', what: 'On your own', strength: 'strong', item: 'variant', right: true, unseenAlone: true })
    expect(proof('graphs')).toBe('proven')
  })
  it('a pass with help counts as medium and does not prove', () => {
    record({ card: 'graphs', what: 'Your turn', strength: 'medium', item: 'turn', right: true })
    record({ card: 'graphs', what: 'On your own', strength: 'strong', item: 'variant', right: true, unseenAlone: true })
    expect(proof('graphs')).toBe('practising')
  })
  it('a good mark alone lands Practising, never Proven (CARD-08)', () => {
    record({ card: 'sched', what: '24 of 30', strength: 'strong', item: 'midsem', right: true, grade: true })
    expect(proof('sched')).toBe('practising')
    expect(meetsBar(evidenceFor('sched'))).toBe(false)
  })
  it('weak evidence never proves (CARD-11)', () => {
    expect(proofOf([{ card: 'x', what: 'I know this', strength: 'weak', item: 'a', right: true, day: 0 }], 'new')).toBe('claimed')
  })
})

describe('points follow strength (PTS-02..05)', () => {
  it('strong pays in full, medium half, shown nothing, each item once', () => {
    const before = journey.points
    const full = record({ card: 'graphs', what: 'Your turn', strength: 'strong', item: 'turn', right: true })
    const half = record({ card: 'bst', what: 'Your turn', strength: 'medium', item: 'turn', right: true })
    const none = record({ card: 'recursion', what: 'Your turn', strength: 'weak', item: 'turn', right: false })
    const again = record({ card: 'graphs', what: 'Your turn', strength: 'strong', item: 'turn', right: true })
    expect(half).toBe(Math.round(full / 2))
    expect(none).toBe(0)
    expect(again).toBe(0)
    expect(journey.points).toBe(before + full + half)
  })
})

describe('ECO-09: the level-up pays once', () => {
  it('pays the Beginner bonus the first time a card reaches proven, and never again', () => {
    const start = journey.points
    const a = record({ card: 'sql', what: 'Your turn', strength: 'strong', item: 'turn', right: true })
    const b = record({ card: 'sql', what: 'On your own', strength: 'strong', item: 'variant', right: true, unseenAlone: true })
    const c = record({ card: 'sql', what: 'On your own', strength: 'strong', item: 'variant2', right: true, unseenAlone: true })
    expect(b - a).toBe(LEVEL_UP.beginner)
    expect(c).toBe(a)
    expect(journey.points).toBe(start + a + b + c)
  })
  it('Advanced pays more', () => expect(levelUpFor({ advanced: true })).toBe(120))
})
